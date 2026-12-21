import asyncio
import base64
import os
import secrets
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, os.environ.get('QUEUE_TEST_RUNTIME', str(Path(__file__).resolve().parents[2]/'assets/runtime')))
from aiohttp import ClientSession, CookieJar, web
from aiohttp.test_utils import TestServer
from queue_http import install_queue, QUEUE_UI_VERSION


class MorningCaptchaTests(IsolatedAsyncioTestCase):
    async def test_morning_web_reservation_requires_single_use_captcha(self):
        async def identity(request):return {'admin':False}
        async def forbidden(*args,**kwargs):raise AssertionError('Fixture must not control hosts')
        with tempfile.TemporaryDirectory() as temporary:
            app=web.Application()
            settings=dict(database=str(Path(temporary)/'queue.db'),unified_queue=True,
                agent_reservations_enabled=True,agent_morning_booking_block=True,morning_web_captcha=True,
                timezone='Asia/Shanghai',strict_nights=True,midnight_separation=True,overtime_control=True,
                night_carryover_cutoff_hour=9,normal_enqueue_daytime_only=True,monitor_processes=True)
            cfg=dict(nodes={'a':{},'b':{}},audit_log=str(Path(temporary)/'audit.jsonl'),task_queue=settings)
            with patch('queue_monitor.QueueMonitor.poll'):
                store=install_queue(app,cfg,identity,forbidden,forbidden)
                async with TestServer(app) as server, ClientSession(cookie_jar=CookieJar(unsafe=True)) as client:
                    headers={'Origin':str(server.make_url('')).rstrip('/'),'X-A5-Queue':'queue-v1'}
                    async def post(operation,data,version=None):
                        request_headers={**headers}
                        if version is not None:
                            request_headers['X-A5-Queue-UI-Version']=version
                        async with client.post(server.make_url('/a5-queue/api/'+operation),json=data,headers=request_headers) as reply:
                            return reply.status,await reply.json()
                    stamp=datetime(2026,12,17,9,0,tzinfo=ZoneInfo('Asia/Shanghai')).timestamp()
                    data=dict(purpose='Fixture',machine='auto',cards=1,requested_seconds=1800,notifications_ready=True)
                    with patch('queue_captcha.time.time',return_value=stamp) as clock:
                        self.assertEqual((await post('login',{'employee':'u12345678','name':'Fixture'}))[0],200)
                        status,stale=await post('enqueue',data)
                        self.assertEqual(status,428)
                        self.assertIn('刷新页面',stale['message'])
                        status,current=await post('enqueue',data,QUEUE_UI_VERSION)
                        self.assertEqual(status,428)
                        self.assertIn('请获取新的图片验证码',current['message'])
                        agent={'operation':secrets.token_hex(16),'request':{k:v for k,v in data.items() if k!='notifications_ready'}}
                        self.assertEqual((await post('agent-enqueue',agent))[0],403)
                        with patch('queue_captcha.secrets.choice',side_effect=list('AB234')):
                            status,challenge=await post('captcha-create',data)
                        self.assertEqual(status,200,challenge)
                        self.assertTrue(base64.b64decode(challenge['image']).startswith(bytes.fromhex('89504e470d0a1a0a')))
                        self.assertNotIn('answer',challenge)
                        response={**data,'captcha_id':challenge['captcha_id'],'captcha_answer':'AB234'}
                        self.assertEqual((await post('enqueue',{**response,'cards':2}))[0],428)
                        async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as other:
                            async with other.post(server.make_url('/a5-queue/api/login'),json={'employee':'u12345678','name':'Fixture'},headers=headers) as response2:
                                self.assertEqual(response2.status,200)
                            async with other.post(server.make_url('/a5-queue/api/enqueue'),json=response,headers=headers) as response2:
                                self.assertEqual(response2.status,428)
                        self.assertEqual((await post('enqueue',{**response,'captcha_answer':'ZZZZZ'}))[0],422)
                        ok,created=await post('enqueue',response)
                        self.assertEqual(ok,200,created)
                        self.assertEqual((await post('enqueue',response))[1]['job'],created['job'])
                        self.assertEqual((await post('enqueue',data))[0],428)
                        with patch('queue_captcha.secrets.choice',side_effect=list('CD345')):
                            second=await post('captcha-create',data)
                        self.assertEqual(second[0],200)
                        clock.return_value=stamp+121
                        self.assertEqual((await post('enqueue',{**data,'captcha_id':second[1]['captcha_id'],'captcha_answer':'CD345'}))[0],428)
                        clock.return_value=stamp+3600
                        self.assertEqual((await post('enqueue',data))[0],200)
                    with store.db() as database:
                        self.assertEqual(database.execute('SELECT count(*) FROM unified_tasks').fetchone()[0],2)
