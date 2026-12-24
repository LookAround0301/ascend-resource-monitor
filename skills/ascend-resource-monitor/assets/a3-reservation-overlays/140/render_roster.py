"""Render private files for the existing A3 139/140 site without editing a live install."""
import argparse
import copy
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit

from agent_url import agent_url


def path(value):
    value = str(value)
    if not re.fullmatch(r'/[a-zA-Z0-9_./-]+', value) or '..' in Path(value).parts:
        raise ValueError('Expected a plain absolute deployment path')
    return value


def proxy_config(config, port):
    result = copy.deepcopy(config)
    for target in result['nodes'].values():
        control = urlsplit(target['url'])
        if control.scheme != 'https' or not control.hostname:
            raise ValueError('The workload agent must use HTTPS')
        target['roster_url'] = 'https://{}:{}'.format(control.hostname, port)
        agent_url(target, '/roster')
    return result


def render(agent, root, runtime, workdir, port, proxy=None):
    root, runtime, workdir = map(path, (root, runtime, workdir))
    if not 1024 <= port <= 65535 or port == agent.get('port', 18084):
        raise ValueError('Choose an unused, unprivileged roster port')
    ip = ipaddress.IPv4Address(agent['listen_ip'])
    if ip.is_unspecified or ip.is_multicast:
        raise ValueError('Choose a specific node address')
    owners = path(agent['guard']['owners_file'])
    if str(PurePosixPath(owners).parent) != root + '/data/personnel':
        raise ValueError('Unexpected personnel directory')
    config = {key: agent[key] for key in ('node', 'ca', 'cert', 'key', 'listen_ip')}
    config.update(port=port, guard={'owners_file': owners},
                  audit_log=root + '/logs/personnel/audit.jsonl')
    # The service sees only the chosen empty work directory under its parent.
    parent = str(PurePosixPath(workdir).parent)
    if parent == '/':
        raise ValueError('Use a dedicated work subdirectory')
    service = f"""[Unit]
Description=A3 personnel roster (mTLS)
After=network-online.target
Wants=network-online.target
RequiresMountsFor={root} {workdir}

[Service]
User=am-roster139140
Group=am-roster139140
BindReadOnlyPaths={workdir}:{parent}
WorkingDirectory={parent}
ExecStart=/usr/bin/python3 -EsB {runtime}/roster_agent.py --config {root}/config/roster.json
Restart=on-failure
RestartSec=5
UMask=0077
NoNewPrivileges=true
PrivateTmp=true
PrivateDevices=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths={root}/data/personnel {root}/logs/personnel
InaccessiblePaths=-/var/run/docker.sock
RestrictAddressFamilies=AF_INET AF_INET6
CapabilityBoundingSet=

[Install]
WantedBy=multi-user.target
"""
    # Reset the old writable list. The guard still reads the exact same file.
    drop_in = f"""[Service]
ReadWritePaths=
ReadWritePaths={root}/data/container-guard {root}/data/control-operations {root}/logs/control-agent
ReadOnlyPaths={root}/data/personnel
"""
    files = {'roster.json': json.dumps(config, indent=2) + '\n',
             'ascend-a3-139-140-roster.service': service, '80-roster-readonly.conf': drop_in}
    if proxy is not None:
        files['proxy.json'] = json.dumps(proxy_config(proxy, port), ensure_ascii=False, indent=2) + '\n'
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('agent', 'root', 'runtime', 'workdir', 'output'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--proxy', type=Path)
    parser.add_argument('--port', type=int, default=18085)
    args = parser.parse_args()
    agent = json.loads(args.agent.read_bytes())
    proxy = json.loads(args.proxy.read_bytes()) if args.proxy else None
    files = render(agent, args.root, args.runtime, args.workdir, args.port, proxy)
    os.umask(0o077)
    args.output.mkdir(mode=0o700)
    for name, content in files.items():
        with (args.output / name).open('x', encoding='utf-8') as dest:
            dest.write(content)


if __name__ == '__main__':
    main()
