"""Isolated A3 contracts. Run via scripts/tests/test_a3_reservation_overlays.py."""
from datetime import datetime
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from container_guard import ContainerGuard
from control_common import ControlError, StopEngine
from node_unavailability import NodeUnavailability
import queue_http
from queue_monitor import QueueMonitor
from queue_store import QueueStore
from queue_unified import UnifiedQueue
from queue_unified_ui import HOME_JS, QUEUE_UI_VERSION

SITE = os.environ['A3_TEST_SITE']
NODES = ('node-101', 'node-103') if SITE == '103' else ('node-25-139', 'node-25-140')
ZONE = 'Asia/Shanghai'
LOAN = dict(node=NODES[0], from_date='2030-01-01', through_date='2030-01-03',
            start='10:51', end='24:00', continuous=True, reason='机器外借')


def stamp(value):
    return datetime.fromisoformat(value).replace(tzinfo=ZoneInfo(ZONE)).timestamp()


class SchedulingTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(Path(queue_http.__file__).parent.name, SITE)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.store = QueueStore(self.root / 'test.db')
        self.user = self.store.user(self.store.login_without_password('a00000001', 'Owner'))
        clock = patch('queue_unified.time', wraps=time)
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.clock.time.return_value = stamp('2030-01-02T11:30')

    def queue(self):
        return UnifiedQueue(self.store, NODES, timezone=ZONE, cards_per_node=16,
                            strict_nights=True, normal_priority=True, midnight_separation=True,
                            daily_reset=True, overtime_control=True, night_carryover_cutoff_hour=9,
                            normal_max_seconds=7200, node_unavailability=[LOAN],
                            **({'night_start_hour': 2} if SITE == '103' else {}))

    def request(self, machine='auto'):
        return dict(machine=machine, cards=16, cards_per_node=16,
                    requested_seconds=3600, notifications_ready=True)

    def test_preferences_and_edit_without_purpose(self):
        slots = [24, 25, 26, 27]
        self.queue().set_default_avoid_slots(self.user, slots, True)
        queue = self.queue()
        other = self.store.user(self.store.login_without_password('a00000002', 'Other'))
        self.assertFalse(queue.view(other)['default_avoid_full_duration'])
        self.assertTrue(queue.view(self.user)['default_avoid_full_duration'])
        job = queue.enqueue(self.user, self.request())

        def row():
            return next(r for r in queue.view(self.user)['tasks'] if r['id'] == job)

        self.assertEqual(row()['estimated_start'], stamp('2030-01-02T14:00'))
        queue.update_avoid_slots(self.user, job, slots, whole=False)
        self.assertEqual(row()['state'], 'ready')
        self.assertEqual(set(row()['allocations']), {NODES[1]})
        change = dict(machine=NODES[1], cards=8, cards_per_node=16,
                      requested_seconds=5400, offer_id=row()['offer_id'])
        with self.assertRaises(ControlError):
            queue.update_reservation(other, job, change)
        queue.update_reservation(self.user, job, change)
        edited = row()
        self.assertEqual((edited['fixed_node'], edited['cards'], edited['requested_seconds']),
                         (NODES[1], 8, 5400))
        self.assertNotIn('purpose', edited)
        self.assertNotIn('预约事项', HOME_JS)
        self.assertIn('保存个人偏好', HOME_JS)
        self.assertIn('整段任务避开', HOME_JS)

    def test_loan_protects_all_cards_across_midnight(self):
        queue = self.queue()
        settings = dict(cards_per_node=16, timezone=ZONE, node_unavailability=[LOAN])
        monitor = QueueMonitor(NODES, settings, None)
        state = monitor.decorate(queue.view(self.user))
        self.assertEqual(state['card_usage'][NODES[0]], ['unavailable'] * 16)
        self.assertNotIn('unavailable', state['card_usage'][NODES[1]])
        for machine in (NODES[0], 'dual'):
            with self.assertRaisesRegex(ControlError, '外借'):
                queue.enqueue(self.user, self.request(machine))
        self.clock.time.return_value = stamp('2030-01-04T10:00')
        queue.enqueue(self.user, dict(self.request('dual'), cards=32))
        self.assertEqual(set(queue.view(self.user)['tasks'][0]['allocations']), set(NODES))

    def test_guard_resumes_at_exclusive_end_and_preserves_switch(self):
        state = self.root / 'guard.json'
        state.write_text('{"version":1,"enabled":true,"entries":{}}', encoding='utf-8')
        settings = dict(enabled=True, state_file=str(state), timezone=ZONE, node_unavailability=[LOAN])
        engine = StopEngine(dict(node=NODES[0], guard=settings), Mock(), lambda: set(), lambda event: None)
        guard = ContainerGuard(engine, lambda: [], lambda row: True)
        guard.discover = Mock()
        with patch('container_guard.time.time', return_value=stamp('2030-01-03T23:59:59.999')):
            guard.scan()
            guard.discover.assert_not_called()
            self.assertTrue(guard.enabled())
        with patch('container_guard.time.time', return_value=stamp('2030-01-04T00:00')):
            guard.scan()
            guard.discover.assert_called_once()
            self.assertTrue(guard.enabled())

    def test_daily_loan_repeats_only_inside_date_range(self):
        rule = dict(LOAN, continuous=False, start='08:00', end='14:00')
        windows = NodeUnavailability(NODES, [rule], ZONE)
        for day in ('01', '02', '03'):
            self.assertTrue(windows.active(NODES[0], stamp(f'2030-01-{day}T08:00')))
            self.assertFalse(windows.active(NODES[0], stamp(f'2030-01-{day}T14:00')))
        self.assertFalse(windows.active(NODES[0], stamp('2030-01-04T09:00')))
        self.assertFalse(windows.active(NODES[1], stamp('2030-01-02T09:00')))


class WhitelistTests(unittest.IsolatedAsyncioTestCase):
    async def test_verified_name_repair_and_fresh_authorization(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        employee = 'p_example' if SITE == '103' else 'a00000001'
        person = dict(employee=employee, name='Owner')
        rosters = {node: [person] for node in NODES}

        async def roster(node, path, data=None):
            self.assertEqual(path, '/roster')
            return dict(node=node, people=rosters[node])

        async def identity(request):
            return {'admin': False, 'user': None}

        app = web.Application()
        config = dict(nodes={n: {} for n in NODES}, audit_log=str(root / 'audit.jsonl'),
                      task_queue=dict(database=str(root / 'test.db'), unified_queue=True,
                                      cards_per_node=16, timezone=ZONE, require_personnel_whitelist=True))
        store = queue_http.install_queue(app, config, identity, identity, agent_override=roster)
        original = store.user(store.login_without_password(employee, 'Old name'))
        async with TestClient(TestServer(app)) as client:
            headers = {'Origin': str(client.make_url('')).rstrip('/'), 'X-A5-Queue': 'queue-v1',
                       'X-A5-Queue-UI-Version': QUEUE_UI_VERSION}

            async def post(operation, payload, status=200):
                response = await client.post('/a5-queue/api/' + operation, json=payload, headers=headers)
                result = await response.json()
                self.assertEqual(response.status, status, result)
                return result

            await post('login', dict(person, name='Old name'), 403)
            await post('login', person)
            state = await (await client.get('/a5-queue/api/state', headers=headers)).json()
            self.assertTrue(state['reservation_allowed'])
            self.assertEqual((state['user']['id'], state['user']['name']), (original['id'], 'Owner'))
            request = dict(machine='auto', cards=8, cards_per_node=16,
                           requested_seconds=3600, notifications_ready=True)
            await post('enqueue', request)
            rosters[NODES[1]].clear()
            await post('enqueue', request, 403)
            await post('unified-avoid-default', dict(avoid_slots=[], confirmed=True), 403)
            with store.db() as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM unified_tasks').fetchone()[0], 1)
