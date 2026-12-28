"""Render the A3 per-host home and per-volume shared capacity cards offline."""
import argparse
import copy
import json
from pathlib import Path

NODES = {
    'ascend-101-103': ('node-101', 'node-103'),
    'a3-139-140': ('node-25-139', 'node-25-140'),
}
SHARED = ((5, '/mnt/share', 'nfs4'), (27, '/mnt/data_all', 'fuse.glusterfs'),
          (6, '/mnt/weight', 'nfs4'))


def usage(selector, window=False):
    def metric(name):
        expr = 'node_filesystem_' + name + '_bytes' + selector
        return f'last_over_time({expr}[90s])' if window else expr

    avail, size, free = map(metric, ('avail', 'size', 'free'))
    # Remove reserved blocks from the denominator, as in df.
    # Keep the provisioned history expression byte-stable on repeated renders.
    lower_bound = ' 1' if window else '1'
    return f'100 * (1 - {avail} / clamp_min(({size} - {free} + {avail}),{lower_bound}))'


def card(source, panel_id, x, mount, fstype, nodes):
    shared = len(nodes) > 1
    label = '共享' if shared else nodes[0]
    matcher = 'node=~"' + '|'.join(nodes) + '"' if shared else f'node="{label}"'
    selector = f'{{job="node",{matcher},mountpoint="{mount}",fstype="{fstype}"}}'
    # Compute each ratio before reducing across replicas of the same volume.
    percent = f'max({usage(selector, window=True)}) or vector(-1)'
    avail = f'min(last_over_time(node_filesystem_avail_bytes{selector}[90s])) or vector(-1)'
    description = ('同一共享卷只显示一次。取组内有效采样中较高的使用率和较小的可用空间，不累加。'
                   if shared else '本机独立分区。')
    return {
        'id': panel_id, 'type': 'stat', 'title': f'{label} · {mount}',
        'gridPos': dict(x=x, y=4, w=min(5, 24 - x), h=4),
        'datasource': copy.deepcopy(source),
        'description': description + '使用率按普通用户可用空间计算，排除文件系统保留块。超过 90 秒没有数据时显示采集缺失。',
        'targets': [dict(refId=ref, expr=expr, instant=True, range=False, legendFormat=title)
                    for ref, expr, title in [('A', percent, '使用率'), ('B', avail, '可用')]],
        'fieldConfig': {
            'defaults': dict(unit='percent', decimals=1, color=dict(mode='fixed', fixedColor='blue'),
                             noValue='采集缺失', mappings=[{'type': 'value', 'options': {
                                 '-1': dict(text='采集缺失', color='gray', index=0)}}]),
            'overrides': [{'matcher': dict(id='byFrameRefID', options='B'), 'properties': [
                dict(id='unit', value='bytes'), dict(id='decimals', value=2),
                dict(id='color', value=dict(mode='fixed', fixedColor='light-blue'))]}],
        },
        'options': dict(reduceOptions=dict(calcs=['lastNotNull'], fields='', values=False),
                        orientation='vertical', textMode='value_and_name', colorMode='value',
                        graphMode='none', justifyMode='center', wideLayout=False),
    }


def with_disk_cards(dashboard):
    nodes = NODES.get(dashboard.get('uid'))
    if not nodes:
        raise ValueError('Expected an A3 site dashboard')
    result = copy.deepcopy(dashboard)
    panels = {p['id']: p for p in result['panels']}
    base = set(range(1, 23))
    monitors = {23, 24}
    cards = {25, 26, 27}
    if len(panels) != len(result['panels']) or set(panels) not in (
            base, base | monitors, base | cards, base | cards | monitors):
        raise ValueError('Unexpected panel IDs in the A3 site layout')
    source = panels[5]['datasource']
    if source.get('type') != 'prometheus' or source != panels[6]['datasource']:
        raise ValueError('Expected a single Prometheus datasource for disk cards')
    if monitors <= panels.keys():
        for index, title in [(23, '监控盘使用率'), (24, '监控盘可用空间')]:
            p = panels[index]
            if p['type'] != 'stat' or not p['title'].startswith(title) or '/mnt/data1' not in p['title']:
                raise ValueError('Unexpected panel in the former monitoring row')
            del panels[index]
    new = [card(source, 25 + i, 5 * i, '/home', 'ext4', [node]) for i, node in enumerate(nodes)]
    new.extend(card(source, key, 10 + 5 * i, path, fs, nodes)
               for i, (key, path, fs) in enumerate(SHARED))
    if cards <= panels.keys():
        if any(panels[p['id']]['title'] != p['title'] or panels[p['id']]['type'] != 'stat'
               for p in new):
            raise ValueError('Unexpected panel in the capacity row')
    elif (panels[5]['title'], panels[6]['title']) != ('共享盘剩余容量', '共享盘使用率'):
        raise ValueError('Expected the two legacy shared capacity cards')
    panels.update({p['id']: p for p in new})

    if panels[15]['title'] != '本地磁盘使用率' or panels[16]['title'] != '共享存储可用容量':
        raise ValueError('Expected the local and shared history panels')
    local, = panels[15]['targets']
    shared, = panels[16]['targets']
    root = '{node=~"$node",mountpoint="/",fstype!~"tmpfs|overlay"}'
    home = '{job="node",node=~"$node",mountpoint="/home",fstype="ext4"}'
    local['expr'] = (f'(100 * (1 - node_filesystem_avail_bytes{root} / node_filesystem_size_bytes{root}))'
                     f' or ({usage(home)})')
    shared['expr'] = ('min by (mountpoint) (node_filesystem_avail_bytes{job="node",node=~"$node",'
                      'mountpoint=~"/mnt/share|/mnt/data_all|/mnt/weight",fstype=~"nfs4|fuse.glusterfs"})')
    panels[15]['description'] = '根分区沿用原有口径。/home 按普通用户可用空间计算，与上方各机器的使用率口径一致。'
    panels[16]['description'] = '每个共享挂载点一条曲线，取所选机器中较小的可用空间。'

    # Anchor the existing body to the process table. Old queue embeds overlapped it.
    for i in range(1, 5):
        panels[i]['gridPos'].update(x=(i - 1) * 6, y=0, w=6)
    shift = 8 - panels[19]['gridPos']['y']
    for i in range(7, 23):
        panels[i]['gridPos']['y'] += shift
    panels[21]['gridPos']['y'] = 8 + panels[19]['gridPos']['h']
    occupied = set()
    for panel in panels.values():
        g = panel['gridPos']
        if min(g['x'], g['y']) < 0 or min(g['w'], g['h']) <= 0 or g['x'] + g['w'] > 24:
            raise ValueError('Unexpected Grafana panel bounds')
        for x in range(g['x'], g['x'] + g['w']):
            for y in range(g['y'], g['y'] + g['h']):
                if (x, y) in occupied:
                    raise ValueError('Overlapping dashboard panels')
                occupied.add((x, y))
    result['panels'] = sorted(panels.values(), key=lambda p: (p['gridPos']['y'], p['gridPos']['x']))
    if result != dashboard:
        result['version'] = dashboard.get('version', 0) + 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    dashboard = with_disk_cards(json.loads(args.source.read_text(encoding='utf-8-sig')))
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(dashboard, output, indent=2, ensure_ascii=False)
        output.write('\n')


if __name__ == '__main__':
    main()
