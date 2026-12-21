import os
from pathlib import Path
import secrets
import sys
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0,os.environ.get('A5_TEST_RUNTIME',str(Path(__file__).resolve().parents[2]/'assets/runtime')))
from aiohttp import web, ClientSession, CookieJar
from aiohttp.test_utils import TestServer
from queue_http import install_queue


class NodeWindowHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.clock=patch('queue_unified.time.time',return_value=datetime(2026,11,26,9,tzinfo=ZoneInfo('Asia/Shanghai')).timestamp())
        self.clock.start()
        async def identity(request):return {'admin':False}
        async def forbidden(*args,**kw):raise AssertionError('No host control in isolated test')
        config=dict(nodes={'a':{},'b':{}},audit_log=str(Path(self.temp.name)/'audit'),task_queue=dict(
            database=str(Path(self.temp.name)/'queue.db'),unified_queue=True,timezone='Asia/Shanghai',
            agent_reservations_enabled=True,node_unavailability=[dict(node='a',start='08:00',end='14:00',from_date='2026-11-26')]))
        app=web.Application();install_queue(app,config,identity,forbidden,forbidden)
        self.server=TestServer(app);await self.server.start_server()
        self.session=ClientSession(cookie_jar=CookieJar(unsafe=True))
        response=await self.post('login',dict(employee='a00000001',name='Fixture'))
        self.assertEqual(response.status,200)

    async def asyncTearDown(self):
        await self.session.close();await self.server.close();self.clock.stop();self.temp.cleanup()

    async def post(self,operation,data):
        return await self.session.post(self.server.make_url('/a5-queue/api/'+operation),json=data,
            headers={'Origin':str(self.server.make_url('')).rstrip('/'),'X-A5-Queue':'queue-v1'})

    async def test_browser_and_agent_share_node_window(self):
        response=await self.post('enqueue',dict(purpose='Window test',machine='a',cards=8,requested_seconds=3600,notifications_ready=True))
        self.assertEqual(response.status,200,await response.text());browser_job=(await response.json())['job']
        response=await self.post('agent-enqueue',dict(operation=secrets.token_hex(16),request=dict(
            purpose='Window test',machine='b',cards=8,requested_seconds=3600)))
        self.assertEqual(response.status,200,await response.text());agent_job=(await response.json())['job']
        response=await self.session.get(self.server.make_url('/a5-queue/api/state'))
        state=await response.json();rows={r['id']:r for r in state['tasks']}
        self.assertTrue(state['node_unavailability'][0]['active'])
        self.assertEqual(rows[browser_job]['state'],'queued')
        self.assertEqual(rows[browser_job]['estimated_start']-state['server_time'],5*3600)
        self.assertEqual(rows[agent_job]['state'],'ready')
        response=await self.post('agent-action',dict(operation=secrets.token_hex(16),job=browser_job,action='claim',offer_id='f'*32))
        self.assertEqual(response.status,409)


if __name__=='__main__':unittest.main()
