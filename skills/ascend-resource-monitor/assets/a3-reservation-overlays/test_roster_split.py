"""A3 139/140 personnel tests. Use only temporary data and loopback listeners."""
import http.client
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from agent_url import agent_url
import container_agent
import control_proxy
from control_common import audit
from personnel_roster import RosterStore
import queue_http
from render_roster import render
import roster_agent


class ServiceTests(unittest.TestCase):
    def test_render(self):
        cfg = dict(node='node-a', listen_ip='192.0.2.1', port=18084, ca='ca', cert='server',
                   key='key', guard=dict(owners_file='/site/data/personnel/list.json'),
                   task_queue=dict(enabled=True))
        proxy = dict(nodes={'node-a': {'url': 'https://192.0.2.1:18084'}}, manual_controls=True)
        args = (cfg, '/site', '/site/control', '/work/monitor')
        with self.assertRaises(ValueError):
            render(*args, 18084)
        files = render(*args, 18085, proxy)
        unit = files['ascend-a3-139-140-roster.service']
        self.assertIn('User=am-roster139140\n', unit)
        self.assertIn('CapabilityBoundingSet=\n', unit)
        self.assertIn('ReadOnlyPaths=/site/data/personnel\n', files['80-roster-readonly.conf'])
        self.assertNotIn('task_queue', json.loads(files['roster.json']))
        self.assertNotIn('roster_url', proxy['nodes']['node-a'])
        target = json.loads(files['proxy.json'])['nodes']['node-a']
        for path in ('/roster', '/roster/remove'):
            self.assertEqual(agent_url(target, path), 'https://192.0.2.1:18085' + path)
        for path in ('/guard', '/guard/switch', '/whitelist', '/queue/owned?employee=a00000001'):
            self.assertEqual(agent_url(target, path), target['url'] + path)
        for bad in (target['url'], 'http://192.0.2.1:18085', 'https://192.0.2.2:18085'):
            with self.assertRaises(ValueError):
                agent_url(dict(target, roster_url=bad), '/roster')

    def test_workload_agent_does_not_serve_people(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), container_agent.make_handler(None))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for method, path in [('GET', '/roster'), ('POST', '/roster'), ('POST', '/roster/remove')]:
            with self.subTest(method=method, path=path):
                self.assertEqual(call(server, method, path)[0], 404)


def call(server, method, path, data=None):
    client = http.client.HTTPConnection(*server.server_address, timeout=4)
    try:
        client.request(method, path, json.dumps(data) if data else None, {'Content-Type': 'application/json'})
        response = client.getresponse()
        return response.status, json.loads(response.read())
    finally:
        client.close()


class ProxyTests(unittest.IsolatedAsyncioTestCase):
    async def test_personnel_and_queue_share_the_dedicated_endpoint(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        nodes, ports = {}, {}
        for i, node in enumerate(('node-a', 'node-b'), 1):
            target = dict(url=f'https://127.0.0.{i}:18084', roster_url=f'https://127.0.0.{i}:18085')
            nodes[node] = target
            people = root / (node + '.json')
            people.write_text(json.dumps(dict(employee_names={'a00000001': 'Owner'}, other=[1])))
            events = root / (node + '.audit')
            engine = SimpleNamespace(config=dict(node=node, guard=dict(owners_file=str(people))),
                                     lock=threading.RLock(), write_audit=lambda e, log=events: audit(log, e))
            handler = roster_agent.make_handler(RosterStore(engine))
            server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            ports[target['roster_url']] = server.server_port
        for method, path in [('GET', '/guard'), ('POST', '/stop'), ('POST', '/guard/switch'),
                             ('GET', '/queue/containers'), ('POST', '/whitelist')]:
            self.assertEqual(call(server, method, path)[0], 404)

        def loopback(node, path):
            url = agent_url(node, path)
            self.assertEqual(url, node['roster_url'] + path)
            return 'http://127.0.0.1:%d' % ports[node['roster_url']] + path

        async def user(request):
            if 'Authorization' not in request.headers:
                raise web.HTTPUnauthorized()
            return web.json_response(dict(id=1, login='Admin', orgId=1, isGrafanaAdmin=True))

        async def orgs(request):
            return web.json_response([])

        grafana = web.Application()
        grafana.router.add_get('/api/user', user)
        grafana.router.add_get('/api/user/orgs', orgs)
        async with TestServer(grafana) as upstream:
            config = dict(grafana_url=str(upstream.make_url('')).rstrip('/'), audit_log=str(root / 'proxy'),
                          nodes=nodes, task_queue=dict(database=str(root / 'queue.db'),
                          unified_queue=True, timezone='Asia/Shanghai', cards_per_node=16,
                          require_personnel_whitelist=True))
            app = control_proxy.create_app(config, agent_override=True)
            app['tls'] = True
            with patch.object(control_proxy, 'agent_url', loopback), patch.object(queue_http, 'agent_url', loopback):
                async with TestClient(TestServer(app)) as client:
                    origin = str(client.make_url('')).rstrip('/')
                    admin = {'Origin': origin, 'X-A5-Control': 'stop-v1', 'Authorization': 'Basic Admin'}
                    queue = {'Origin': origin, 'X-A5-Queue': 'queue-v1'}
                    person = dict(employee='b00000002', name='New')
                    data = dict(person, confirmed=True)
                    url = '/a5-control/roster'
                    login = '/a5-queue/api/login'
                    self.assertEqual((await client.get(url)).status, 401)
                    self.assertEqual((await client.post(login, json=person, headers=queue)).status, 403)
                    for changed in (True, False):
                        res = await client.post(url + '/add', json=data, headers=admin)
                        self.assertEqual(res.status, 200, await res.text())
                        self.assertEqual([r['changed'] for r in (await res.json())['results']], [changed] * 2)
                    self.assertEqual((await client.post(login, json=person, headers=queue)).status, 200)
                    self.assertEqual((await client.post(url + '/remove', json=data, headers=admin)).status, 200)
                    for node in nodes:
                        self.assertEqual(json.loads((root / (node + '.json')).read_bytes()),
                                         dict(employee_names={'a00000001': 'Owner'}, other=[1]))
                        lines = (root / (node + '.audit')).read_text(encoding='utf-8').splitlines()
                        self.assertEqual([json.loads(e)['result'] for e in lines], ['requested', 'saved'] * 2)
                    del target['roster_url']
                    self.assertEqual((await client.post(url + '/add', json=data, headers=admin)).status, 503)
                    self.assertEqual((await client.post(login, json=person, headers=queue)).status, 503)
