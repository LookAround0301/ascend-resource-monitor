"""Render the A3 guard table using the live view from both site exporters."""
import argparse
import copy
import json
from pathlib import Path
import re

STATUS = {
    'running': ('运行中', 'green'), 'exited': ('已退出', 'text'),
    'paused': ('已暂停', 'yellow'), 'restarting': ('重启中', 'yellow'),
    'created': ('已创建', 'blue'), 'removing': ('移除中', 'orange'),
    'dead': ('异常终止', 'red'), 'unverified': ('待核实', 'orange'),
}
ORDER = ('node', 'employee_ids', 'container', 'container_status', 'guard_state',
         'guard_result', 'container_id')


def with_live_guard(dashboard):
    """Keep the existing data source, node filter, whitelist link and layout."""
    if dashboard.get('uid') not in ('ascend-101-103', 'a3-139-140'):
        raise ValueError('Expected a supported A3 site dashboard')
    result = copy.deepcopy(dashboard)
    panel, = (p for p in result['panels'] if p.get('title') == '容器管控 · 持续拦截')
    target, = panel['targets']
    if (panel['type'] != 'table' or not target.get('instant') or target.get('range')
            or not re.match(r'^[a-zA-Z_]\w*_container_guard_(?:live_)?info\{', target['expr'])):
        raise ValueError('Expected a single instant container guard table')
    # Older templates only selected the process variant of unknown-ID events.
    target['expr'] = target['expr'].replace('_container_guard_info{', '_container_guard_live_info{', 1).replace(
        'guard_state=~"持续拦截|未知工号进程拦截"', 'guard_state=~"持续拦截|未知工号进程拦截|未知工号容器拦截"')
    panel['description'] = ('按主机和完整容器 ID 核对 Docker 清单，显示当前容器名称和运行状态。'
                            '已删除或已获白名单豁免的容器不显示，历史拦截记录保留。'
                            'Docker 查询失败时保留上次确认的容器，并标为“待核实”。最近拦截结果只反映上一次事件。')
    columns, = (t['options'] for t in panel['transformations'] if t['id'] == 'organize')
    if set(columns['indexByName']) not in (set(ORDER), set(ORDER) - {'container_status'}):
        raise ValueError('Unexpected guard columns')
    columns['indexByName'] = {name: index for index, name in enumerate(ORDER)}
    columns['renameByName'].update(container_status='运行状态', guard_result='最近拦截结果')
    overrides = panel['fieldConfig']['overrides']
    matcher = {'id': 'byName', 'options': '运行状态'}
    overrides[:] = [o for o in overrides if o['matcher'] != matcher]
    overrides.append({'matcher': matcher, 'properties': [
        {'id': 'custom.cellOptions', 'value': {'type': 'color-text'}},
        {'id': 'mappings', 'value': [{'type': 'value', 'options': {
            key: {'text': text, 'color': color} for key, (text, color) in STATUS.items()}}]},
        {'id': 'custom.width', 'value': 115}]})
    if result != dashboard:
        result['version'] = dashboard.get('version', 0) + 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    dashboard = with_live_guard(json.loads(args.source.read_text(encoding='utf-8-sig')))
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(dashboard, output, indent=2, ensure_ascii=False)
        output.write('\n')


if __name__ == '__main__':
    main()
