import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

sys.path.insert(0, os.environ.get('A5_TEST_RUNTIME', str(Path(__file__).resolve().parents[2]/'assets/runtime')))
from node_unavailability import NodeUnavailability
from queue_unified import UnifiedQueue
from queue_store import QueueStore
from queue_monitor import QueueMonitor
from control_common import ControlError, StopEngine
from container_guard import ContainerGuard

RULE = dict(node='a', start='08:00', end='14:00', from_date='2026-11-26', reason='机器借用')


def ts(value):
    return datetime.fromisoformat(value).replace(tzinfo=ZoneInfo('Asia/Shanghai')).timestamp()


class NodeWindowTests(unittest.TestCase):
    def test_boundaries_and_repetition(self):
        p = NodeUnavailability(['a','b'], [RULE], 'Asia/Shanghai')
        for value, active in [('2026-11-25T09:00',False),('2026-11-26T07:59:59',False),
                              ('2026-11-26T08:00',True),('2026-11-26T13:59:59',True),
                              ('2026-11-26T14:00',False),('2026-11-27T09:00',True)]:
            self.assertEqual(p.active('a',ts(value)),active,value)
            self.assertFalse(p.active('b',ts(value)))
        limited = NodeUnavailability(['a'], [{**RULE,'through_date':'2026-11-26'}], 'Asia/Shanghai')
        self.assertFalse(limited.active('a',ts('2026-11-27T09:00')))

    def test_invalid_config_is_rejected(self):
        for bad in [dict(RULE,node='c'),dict(RULE,start='14:00'),dict(RULE,end='24:00'),
                    dict(RULE,through_date='2026-11-25')]:
            with self.assertRaises(ValueError):NodeUnavailability(['a','b'],[bad])


class QueueNodeWindowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=QueueStore(Path(self.tmp.name)/'queue.db')
        self.user=self.store.user(self.store.register('u12345678','Test','fixture-password'))
        self.clock=patch('queue_unified.time.time').start();self.addCleanup(patch.stopall)
        self.clock.return_value=ts('2026-11-26T01:00')
        self.q=self.queue([RULE])

    def queue(self,rules):
        return UnifiedQueue(self.store,['a','b'],timezone='Asia/Shanghai',daily_reset=True,
            strict_nights=True,overtime_control=True,normal_priority=True,normal_max_seconds=3600,
            night_carryover_cutoff_hour=9,midnight_separation=True,node_unavailability=rules)

    def add(self,**kw):
        data=dict(purpose='隔离验证',machine='a',cards=8,requested_seconds=3600,
                  notifications_ready=True,avoid_slots=[])
        data.update(kw)
        return self.q.enqueue(self.user,data)

    def row(self,job):
        return next(r for r in self.q.view(self.user)['tasks'] if r['id']==job)

    def test_118_waits_to_14_and_124_can_run_behind_dual(self):
        dual=self.add(machine='dual',cards=16)
        other=self.add(machine='b')
        self.clock.return_value=ts('2026-11-26T09:00')
        self.assertEqual(self.row(dual)['estimated_start'],ts('2026-11-26T14:00'))
        self.assertEqual(self.row(other)['state'],'ready')
        self.assertEqual(self.row(other)['allocations'],{'b':list(range(8))})

    def test_auto_uses_124_and_fixed_118_resumes_without_extra_buffer(self):
        one=self.add()
        auto=self.add(machine='auto')
        self.clock.return_value=ts('2026-11-26T09:00')
        self.assertEqual(self.row(auto)['allocations'],{'b':list(range(8))})
        self.assertEqual(self.row(one)['estimated_start'],ts('2026-11-26T14:00'))
        self.clock.return_value=ts('2026-11-26T14:00')
        self.assertEqual(self.row(one)['state'],'ready')

    def test_fixed_and_dual_nights_clip_at_eight_but_124_at_nine(self):
        start=ts('2026-11-27T00:00')
        a=self.add(night=True,not_before=start,requested_seconds=9*3600)
        b=self.add(machine='b',night=True,not_before=start,requested_seconds=9*3600)
        self.assertEqual(self.row(a)['requested_seconds'],8*3600)
        self.assertEqual(self.row(b)['requested_seconds'],9*3600)
        self.q.action(self.user,a,'cancel');self.q.action(self.user,b,'cancel')
        dual=self.add(machine='dual',cards=16,night=True,not_before=start,requested_seconds=9*3600)
        self.assertEqual(self.row(dual)['requested_seconds'],8*3600)

    def test_night_start_inside_loan_rejected_for_fixed_and_dual(self):
        for machine,cards in [('a',8),('dual',16)]:
            with self.assertRaisesRegex(ControlError,'借用'):
                self.add(machine=machine,cards=cards,night=True,not_before=ts('2026-11-26T08:00'))
        job=self.add(machine='auto',night=True,not_before=ts('2026-11-26T08:00'))
        self.assertEqual(self.row(job)['allocations'],{'b':list(range(8))})

    def test_existing_active_and_future_nights_are_shortened(self):
        self.q=self.queue([])
        self.clock.return_value=ts('2026-11-25T20:00')
        active=self.add(night=True,not_before=ts('2026-11-26T00:00'),requested_seconds=9*3600)
        self.clock.return_value=ts('2026-11-26T01:00')
        with self.store.db() as db:
            db.execute("UPDATE unified_tasks SET state='active',activated=not_before WHERE id=?",(active,))
        future=self.add(night=True,not_before=ts('2026-11-27T00:00'),requested_seconds=9*3600)
        self.q=self.queue([RULE])
        self.assertEqual(self.row(active)['requested_seconds'],8*3600)
        self.assertEqual(self.row(future)['requested_seconds'],8*3600)
        self.clock.return_value=ts('2026-11-26T08:00')
        self.assertEqual(self.q.due_night_tasks(self.clock.return_value),[])
        self.q.tick()
        state=self.q.view(self.user)
        self.assertFalse(any(r['id']==active for r in state['tasks']))
        self.assertTrue(any('机器借用时段' in r['message'] for r in state['alerts']))

    def test_edit_night_to_118_clips_duration_and_remains_fixed(self):
        job=self.add(machine='b',night=True,not_before=ts('2026-11-27T00:00'),requested_seconds=9*3600)
        self.q.update_reservation(self.user,job,dict(machine='a',cards=8,requested_seconds=9*3600))
        self.assertEqual(self.row(job)['requested_seconds'],8*3600)
        self.assertEqual(self.row(job)['allocations'],{'a':list(range(8))})
        self.q.update_reservation(self.user,job,dict(machine='b',cards=8,requested_seconds=9*3600))
        self.assertEqual(self.row(job)['requested_seconds'],9*3600)

    def test_renewal_cannot_cross_window_even_for_urgent(self):
        self.clock.return_value=ts('2026-11-26T14:00')
        job=self.add(requested_seconds=600);row=self.row(job)
        self.q.action(self.user,job,'claim',row['offer_id'])
        self.q.unavailability=NodeUnavailability(['a','b'],[{**RULE,'start':'14:20','end':'15:00'}],'Asia/Shanghai')
        with self.store.db() as db:db.execute('UPDATE unified_tasks SET urgent=1 WHERE id=?',(job,))
        self.clock.return_value=ts('2026-11-26T14:10')
        with self.assertRaisesRegex(ControlError,'借用'):
            self.q.action(self.user,job,'extend',extension_minutes=20)
        self.q.action(self.user,job,'extend',extension_minutes=10)

    def test_repeat_day_and_configuration_removal(self):
        self.clock.return_value=ts('2026-11-27T01:00')
        job=self.add()
        self.assertEqual(self.row(job)['estimated_start'],ts('2026-11-27T14:00'))
        self.q=self.queue([])
        self.assertEqual(self.row(job)['estimated_start'],ts('2026-11-27T09:00'))

    def test_stale_claim_cannot_start_inside_window(self):
        self.q=self.queue([])
        self.clock.return_value=ts('2026-11-26T09:00')
        job=self.add();offer=self.row(job)
        self.q=self.queue([RULE])
        with self.assertRaises(ControlError):self.q.action(self.user,job,'claim',offer['offer_id'])
        self.assertNotEqual(self.row(job)['state'],'active')

    def test_monitor_labels_loan_and_suppresses_registration_alerts(self):
        monitor=QueueMonitor(['a','b'],dict(timezone='Asia/Shanghai',node_unavailability=[RULE]),None)
        monitor.current=Mock(return_value=[dict(node='a',employee='u12345678',name='Test',process_key='p')])
        monitor.classification=Mock(side_effect=AssertionError('Loan processes must not be classified'))
        monitor.card_usage=Mock(return_value={'a':['unreserved_used']*8,'b':['unreserved_empty']*8})
        now=ts('2026-11-26T09:00')
        state=monitor.decorate(dict(server_time=now,tasks=[],user=self.user))
        self.assertEqual(state['card_usage']['a'],['unavailable']*8)
        self.assertEqual(state['card_usage']['b'],['unreserved_empty']*8)
        self.assertEqual(state['alerts'],[])

    def test_guard_pauses_only_during_window_preserving_switch_state(self):
        path=Path(self.tmp.name)/'guard.json';path.write_text('{"version":1,"enabled":true,"entries":{}}')
        config=dict(node='a',guard=dict(enabled=True,state_file=str(path),timezone='Asia/Shanghai',node_unavailability=[RULE]))
        engine=StopEngine(config,Mock(),lambda:set(),lambda event:None)
        guard=ContainerGuard(engine,lambda:[],lambda row:True)
        guard.discover=Mock()
        self.clock.return_value=ts('2026-11-26T09:00');guard.scan()
        guard.discover.assert_not_called();self.assertTrue(guard.enabled())
        self.clock.return_value=ts('2026-11-26T14:00');guard.scan()
        guard.discover.assert_called_once();self.assertTrue(guard.enabled())


if __name__ == '__main__':unittest.main()
