"""Select an internal A3 endpoint from the proxy's trusted configuration."""
from urllib.parse import urlsplit


def agent_url(target, path):
    if path not in ('/roster', '/roster/remove'):
        return target['url'] + path
    # Never retry a personnel operation against the privileged workload agent.
    roster = urlsplit(target['roster_url'])
    control = urlsplit(target['url'])
    if (roster.scheme != 'https' or not roster.hostname or roster.hostname != control.hostname
            or roster.username is not None or roster.path or roster.query or roster.fragment
            or not roster.port or roster.port == (control.port or 443)):
        raise ValueError('Expected a separate HTTPS roster port on this node')
    return target['roster_url'] + path
