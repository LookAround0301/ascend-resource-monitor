"""Stage systemd drop-ins for the two existing A3 central servers."""
import argparse
from pathlib import Path, PurePosixPath
import re


# Deployment name, loopback port, time and size limits. Whichever limit is
# reached first bounds online history on each independent Prometheus instance.
SITES = {
    '103': ('ascend-101-103', 9091, '30d', '40GB'),
    '140': ('a3-139-140', 9090, '7d', '5GB'),
}


def plain_path(value):
    if not re.fullmatch(r'/[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*', value):
        raise ValueError('Expected an absolute path without systemd substitutions')
    if any(part in ('.', '..') for part in value.split('/')):
        raise ValueError('Expected a normalized absolute path')
    return PurePosixPath(value)


def render(site, root, data_parent, workdir, prometheus):
    name, port, days, size = SITES[site]
    root, parent, work, binary = map(plain_path, (root, data_parent, workdir, prometheus))
    data = parent / name
    if PurePosixPath('/mnt/data1') not in parent.parents:
        raise ValueError('Use a dedicated directory on /mnt/data1')
    if PurePosixPath('/mnt/share') not in work.parent.parents:
        raise ValueError('Use a dedicated subdirectory of the shared work area')
    if binary.name != 'prometheus' or binary.parent.parent != root / 'opt':
        raise ValueError('Use the existing site Prometheus executable under root/opt')
    if root == data or root in data.parents or data in root.parents:
        raise ValueError('Separate the existing installation from the data directory')
    if work.parent == root or work.parent in root.parents or root in work.parents:
        raise ValueError('Keep the private work mount separate from the installation')

    def unit(role, settings, database=None):
        mounts = f'/mnt/data1 {work}'
        if role != 'prometheus':
            mounts += f' {root}'
        lines = ['[Unit]', f'RequiresMountsFor={mounts}', 'AssertPathIsMountPoint=/mnt/data1']
        if database:
            lines.append(f'AssertPathExists={data}/{database}')
        lines += ['', '[Service]', f'WorkingDirectory={work.parent}']
        # The existing proxy already provides this private work mount.
        if role != 'proxy':
            lines.append(f'BindReadOnlyPaths={work}:{work.parent}')
        service = 'ascend-welink-export' if role == 'export' else f'ascend-{name}-{role}'
        return service + '.service.d/85-monitor-data1.conf', '\n'.join(lines + settings) + '\n'

    return dict([
        unit('prometheus', [
            f'ReadWritePaths={data}/prometheus', 'ExecStart=',
            f'ExecStart={binary} --config.file={root}/config/prometheus.yml '
            f'--storage.tsdb.path={data}/prometheus --storage.tsdb.retention.time={days} '
            f'--storage.tsdb.retention.size={size} --web.listen-address=127.0.0.1:{port}',
        ]),
        unit('grafana', [
            f'Environment=GF_PATHS_DATA={data}/grafana',
            f'Environment=GF_PATHS_PLUGINS={data}/grafana/plugins',
            f'ReadWritePaths={data}/grafana',
        ], 'grafana/grafana.db'),
        unit('proxy', [
            'ReadWritePaths=', f'ReadWritePaths={root}/logs/queue-proxy',
            f'ReadWritePaths={data}/task-queue',
        ], 'task-queue/queue.db'),
        unit('export', [
            'ReadWritePaths=', f'ReadWritePaths=/var/lib/ascend-welink-export {data}/task-queue',
        ]),
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', required=True, choices=SITES)
    parser.add_argument('--root', required=True, help='Existing site installation directory')
    parser.add_argument('--data-parent', required=True, help='Parent of the site directory on /mnt/data1')
    parser.add_argument('--workdir', required=True, help='Existing empty site work subdirectory')
    parser.add_argument('--prometheus', required=True, help='Absolute path to the deployed executable')
    parser.add_argument('--output', required=True, type=Path, help='New staging directory')
    args = parser.parse_args()
    files = render(args.site, args.root, args.data_parent, args.workdir, args.prometheus)
    args.output.mkdir(mode=0o700, exist_ok=False)
    for relative, content in files.items():
        path = args.output / relative
        path.parent.mkdir(mode=0o700)
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(content)


if __name__ == '__main__':
    main()
