"""Reservation minute precision and the per-request next-morning deadline."""
from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'assets/runtime'))
from control_common import ControlError
from queue_store import QueueStore
from queue_unified import UnifiedQueue
from queue_planner import plan


def stamp(value):
    return datetime.fromisoformat(value).replace(tzinfo=ZoneInfo('Asia/Shanghai')).timestamp()


class UnifiedWindowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = QueueStore(Path(self.temp.name) / 'queue.db')
        self.user = self.store.user(self.store.register('u12345678', 'Fixture', 'test-only-password'))
        self.queue = UnifiedQueue(self.store, ['a', 'b'], timezone='Asia/Shanghai')
        self.now = stamp('2026-11-04T14:00:00')
        self.deadline = stamp('2026-11-05T09:00:00')

    def add(self, **data):
        return self.queue.enqueue(self.user, {'purpose':'测试预约','cards': 1, 'requested_seconds': 90*60,
                                             'notifications_ready': True, **data})

    def test_minutes_and_normal_two_hour_limit(self):
        with patch('queue_unified.time.time', return_value=self.now):
            for seconds in (60, 90*60, 2*3600):
                self.add(requested_seconds=seconds)
            for seconds in (0, 59, 61, 2*3600+60):
                with self.assertRaises(ControlError): self.add(requested_seconds=seconds)
            rows = self.queue.view(self.user)['tasks']
        self.assertEqual([r['requested_seconds'] for r in rows], [60, 5400, 7200])
        self.assertTrue(all(r['finish_before'] == self.deadline for r in rows))

    def test_configurable_one_hour_limit_preserves_existing_and_night_tasks(self):
        with patch('queue_unified.time.time', return_value=self.now):
            existing=self.add(requested_seconds=7200)
            limited=UnifiedQueue(self.store,['a','b'],timezone='Asia/Shanghai',normal_max_seconds=3600)
            self.assertEqual(limited.view(self.user)['normal_max_seconds'],3600)
            self.assertEqual(next(r for r in limited.view(self.user)['tasks'] if r['id']==existing)['requested_seconds'],7200)
            normal=limited.enqueue(self.user,{'purpose':'测试预约','cards':1,'requested_seconds':3600,'notifications_ready':True})
            self.assertTrue(normal)
            with self.assertRaises(ControlError) as error:
                limited.enqueue(self.user,{'purpose':'测试预约','cards':1,'requested_seconds':3660,'notifications_ready':True})
            self.assertIn('普通任务最长 1 小时',str(error.exception))
            night=limited.enqueue(self.user,{'purpose':'测试预约','cards':1,'requested_seconds':7200,'night':True,
                                           'not_before':self.deadline-7200,'notifications_ready':True})
            self.assertTrue(night)
        self.assertEqual(self.queue.normal_max_seconds,7200)

    def test_scheduled_start_and_end_use_deployment_timezone(self):
        with patch('queue_unified.time.time', return_value=self.now):
            self.assertEqual(self.queue.view(self.user)['reservation_window']['end'], self.deadline)
            self.add(night=True, not_before=self.deadline-90*60)
            for start, seconds in [(stamp('2026-11-04T19:59:00'), 120), (self.deadline+60, 60),
                                   (self.now-60, 60), (float('nan'), 60)]:
                with self.assertRaises(ControlError): self.add(night=True, not_before=start, requested_seconds=seconds)
        # Before 9am still means the following calendar day's 9am.
        self.assertEqual(self.queue.cutoff(stamp('2026-11-04T01:00:00')), self.deadline)

    def test_waiting_tasks_never_move_past_original_deadline(self):
        with patch('queue_unified.time.time', return_value=self.now):
            job = self.add()
            self.assertTrue(self.queue.view(self.user)['tasks'][0]['can_claim'])
        with patch('queue_unified.time.time', return_value=self.deadline-60):
            row = self.queue.view(self.user)['tasks'][0]
            self.assertEqual(row['state'], 'queued')
            self.assertTrue(row['window_expired'])
            self.assertFalse(row['allocations'])
            self.assertIsNone(row['estimated_start'])
            with self.assertRaises(ControlError): self.queue.action(self.user, job, 'claim')
            self.queue.action(self.user, job, 'cancel')
            self.assertEqual(self.queue.view(self.user)['tasks'], [])

    def test_expired_deadline_does_not_stop_active_task_or_change_legacy(self):
        with patch('queue_unified.time.time', return_value=self.now):
            job = self.add()
            self.queue.action(self.user, job, 'claim')
        # Reopening/migrating preserves the ongoing task and its deadline.
        reopened = UnifiedQueue(self.store, ['a', 'b'], timezone='Asia/Shanghai')
        with patch('queue_unified.time.time', return_value=self.deadline+3600):
            row = reopened.view(self.user)['tasks'][0]
            self.assertEqual(row['id'], job)
            self.assertEqual(row['state'], 'active')
            self.assertFalse(row['window_expired'])

    def test_backfill_reserves_ten_minutes_before_next_start(self):
        nodes = {'a': list(range(8)), 'b': list(range(8))}
        future = {'id': 'future', 'cards': 8, 'seconds': 3600, 'not_before': 3600,
                  'allowed_nodes': ['a'], 'night': True}
        def run(duration):
            return plan(nodes, [], [future, {'id': 'backfill', 'cards': 8,
                        'seconds': duration, 'allowed_nodes': ['a']}], 0, 600)
        exact = run(3000)
        self.assertEqual(exact[0]['start'], 3600)
        self.assertEqual(exact[1]['start'], 0)
        too_long = run(3001)
        self.assertEqual(too_long[0]['start'], 3600)
        self.assertGreaterEqual(too_long[1]['start'], 3600 + 3600 + 600)

    def test_short_backfill_uses_avoid_window_end_without_buffer(self):
        for capacity in (8, 16):
            nodes={'a':list(range(capacity)),'b':list(range(capacity))}
            first={'id':'first','cards':capacity,'dual':True,'seconds':3600,'avoid_windows':[(0,3600)]}
            later={'id':'later','cards':capacity,'allowed_nodes':['a'],'seconds':4000,'backfill_min_seconds':600}
            rows=plan(nodes,[],[first,later],0.25,600)
            self.assertEqual(rows[0]['start'],3600)
            self.assertEqual(rows[1]['start'],0.25)
            self.assertEqual(rows[1]['seconds'],3599)
            self.assertEqual(rows[1]['backfill_end_before'],3600)
            self.assertTrue(rows[1]['backfill_no_buffer'])

    def test_backfill_keeps_buffer_if_avoidance_did_not_cause_start(self):
        nodes={'a':list(range(8)),'b':list(range(8))}
        first={'id':'first','cards':8,'dual':True,'seconds':3600,'avoid_windows':[(0,3600)]}
        later={'id':'later','cards':8,'allowed_nodes':['b'],'seconds':4000,'backfill_min_seconds':600}
        busy=[{'node':'a','cards':list(range(8)),'start':0,'end':3600}]
        rows=plan(nodes,busy,[first,later],0,600)
        self.assertEqual(rows[0]['start'],3600)
        self.assertEqual(rows[1]['seconds'],3000)
        self.assertEqual(rows[1]['backfill_end_before'],3000)
        self.assertNotIn('backfill_no_buffer',rows[1])

    def test_avoidance_still_determines_start_if_cards_free_during_window(self):
        nodes={'a':list(range(8)),'b':list(range(8))}
        first={'id':'first','cards':8,'dual':True,'seconds':3600,'avoid_windows':[(0,3600)]}
        later={'id':'later','cards':8,'allowed_nodes':['b'],'seconds':4000,'backfill_min_seconds':600}
        busy=[{'node':'a','cards':list(range(8)),'start':0,'end':3000}]
        rows=plan(nodes,busy,[first,later],0,600)
        self.assertEqual(rows[0]['start'],3600)
        self.assertEqual(rows[1]['seconds'],3600)
        self.assertEqual(rows[1]['backfill_end_before'],3600)
        self.assertTrue(rows[1]['backfill_no_buffer'])

    def test_backfill_retains_buffer_for_any_other_overlapping_reservation(self):
        nodes={'a':list(range(8)),'b':list(range(8))}
        jobs=[{'id':'avoid','cards':8,'seconds':3600,'allowed_nodes':['a'],'avoid_windows':[(0,3600)]},
              {'id':'fixed','cards':8,'seconds':3600,'allowed_nodes':['b'],'not_before':3600},
              {'id':'later','cards':8,'dual':True,'seconds':4000,'backfill_min_seconds':600}]
        rows=plan(nodes,[],jobs,0,600)
        self.assertEqual(rows[2]['seconds'],3000)
        self.assertEqual(rows[2]['backfill_end_before'],3000)
        self.assertNotIn('backfill_no_buffer',rows[2])

    def test_unknown_release_does_not_let_later_request_take_required_cards(self):
        nodes={'a':list(range(8)),'b':list(range(8))}
        busy=[{'node':'a','cards':[0], 'start':0,'end':None}]
        first={'id':'first','cards':8,'dual':True,'seconds':600,'start_before':5000,'finish_before':8000}
        later={'id':'later','cards':8,'seconds':600,'allowed_nodes':['b'],'start_before':5000,'finish_before':8000}
        result=plan(nodes,busy,[first,later],1000,600)
        self.assertIsNone(result[0]['start'])
        self.assertIsNone(result[1]['start'])

    def test_unknown_release_preserves_unrelated_node_and_expired_jobs_do_not_block(self):
        nodes={'a':list(range(8)),'b':list(range(8))}
        busy=[{'node':'a','cards':[0], 'start':0,'end':None}]
        first={'id':'first','cards':8,'seconds':600,'allowed_nodes':['a'],'start_before':5000,'finish_before':8000}
        later={'id':'later','cards':8,'seconds':600,'allowed_nodes':['b'],'start_before':5000,'finish_before':8000}
        result=plan(nodes,busy,[first,later],1000,600)
        self.assertIsNone(result[0]['start'])
        self.assertEqual(result[1]['start'],1000)
        first['dual']=True;first['start_before']=1000
        result=plan(nodes,busy,[first,later],1000,600)
        self.assertIsNone(result[0]['start'])
        self.assertEqual(result[1]['start'],1000)

    def test_planner_deadline_includes_duration_but_not_release_buffer(self):
        nodes = {'a': list(range(8)), 'b': list(range(8))}
        jobs = [{'id': 'exact', 'cards': 8, 'dual': True, 'seconds': 600, 'finish_before': 1600}]
        self.assertEqual(plan(nodes, [], jobs, 1000)[0]['start'], 1000)
        busy = [{'node': node, 'cards': cards, 'start': 0, 'end': 1100} for node, cards in nodes.items()]
        jobs.append({'id': 'fits', 'cards': 1, 'seconds': 60, 'finish_before': 1600})
        result = plan(nodes, busy, jobs, 1000)
        self.assertIsNone(result[0]['start'])
        self.assertEqual(result[1]['start'], 1100)

    def test_normal_to_night_has_no_release_gap_on_both_nodes(self):
        nodes={'a':list(range(8)),'b':list(range(8))}
        jobs=[{'id':'normal','cards':8,'dual':True,'seconds':3600},
              {'id':'normal2','cards':8,'dual':True,'seconds':3600},
              {'id':'night','cards':8,'dual':True,'seconds':3600,'night':True}]
        rows=plan(nodes,[],jobs,1000,600)
        self.assertEqual([r['start'] for r in rows],[1000,5200,8800])
        busy=[{'node':n,'cards':cards,'start':0,'end':5200,'direct_end':4600} for n,cards in nodes.items()]
        self.assertEqual(plan(nodes,busy,[jobs[2]],1000,600)[0]['start'],4600)
        self.assertIsNone(plan(nodes,busy,[jobs[2]],4600,600)[0]['start'])

    def test_preexisting_reservation_without_deadline_is_preserved(self):
        with patch('queue_unified.time.time', return_value=self.now):
            job = self.add()
        with self.store.db() as db:
            db.execute('ALTER TABLE unified_tasks DROP COLUMN finish_before')
        reopened = UnifiedQueue(self.store, ['a', 'b'], timezone='Asia/Shanghai')
        with patch('queue_unified.time.time', return_value=self.now):
            row = reopened.view(self.user)['tasks'][0]
        self.assertEqual(row['id'], job)
        self.assertEqual(row['requested_seconds'], 5400)
        self.assertEqual(row['finish_before'], 0)

    def test_fixed_single_node_is_persisted_and_never_falls_back(self):
        with patch('queue_unified.time.time', return_value=self.now):
            full = self.add(machine='a', cards=8)
            self.queue.action(self.user, full, 'claim')
            waiting = self.add(machine='a', cards=1)
            other = self.add(machine='b', cards=3)
            rows = {r['id']: r for r in self.queue.view(self.user)['tasks']}
        self.assertEqual(rows[waiting]['state'], 'queued')
        self.assertEqual(rows[waiting]['fixed_node'], 'a')
        self.assertEqual(set(rows[waiting]['planned_allocations']), {'a'})
        self.assertEqual(set(rows[other]['allocations']), {'b'})
        reopened = UnifiedQueue(self.store, ['a', 'b'], timezone='Asia/Shanghai')
        with patch('queue_unified.time.time', return_value=self.now):
            self.assertEqual(next(r for r in reopened.view(self.user)['tasks'] if r['id'] == waiting)['machine'], 'a')

    def test_auto_single_uses_available_other_node(self):
        with patch('queue_unified.time.time', return_value=self.now):
            full = self.add(machine='a', cards=8)
            self.queue.action(self.user, full, 'claim')
            job = self.add(machine='auto', cards=3)
            row = next(r for r in self.queue.view(self.user)['tasks'] if r['id'] == job)
        self.assertEqual(row['machine'], 'auto')
        self.assertEqual(row['fixed_node'], '')
        self.assertEqual(set(row['allocations']), {'b'})
        self.assertEqual(len(row['allocations']['b']), 3)

    def test_ten_minute_timeout_yields_to_first_blocked_request(self):
        with patch('queue_unified.time.time', return_value=self.now):
            jobs = [self.add(machine='a', cards=8) for _ in range(3)]
            rows = self.queue.view(self.user)['tasks']
            old_offer = rows[0]['offer_id']
            created = {r['id']:r['created'] for r in rows}
            self.assertEqual(rows[0]['claim_before'], self.now+600)
        with patch('queue_unified.time.time', return_value=self.now+599):
            self.assertEqual(self.queue.view(self.user)['tasks'][0]['id'], jobs[0])
        with patch('queue_unified.time.time', return_value=self.now+600):
            self.queue.tick()
            rows = self.queue.view(self.user)['tasks']
            self.assertEqual([r['id'] for r in rows], [jobs[1],jobs[0],jobs[2]])
            self.assertEqual([r['state'] for r in rows], ['ready','queued','queued'])
            self.assertEqual(rows[1]['missed_claims'], 1)
            self.assertEqual({r['id']:r['created'] for r in rows}, created)
            with self.assertRaises(ControlError):self.queue.action(self.user,jobs[0],'claim',old_offer)

    def test_timeout_yields_to_other_account_before_same_owner_on_same_node(self):
        other=self.store.user(self.store.register('u12345679','Other','test-only-password'))
        self.queue=UnifiedQueue(self.store,['a','b'],timezone='Asia/Shanghai',missed_claim_limit=2)
        with patch('queue_unified.time.time',return_value=self.now) as clock:
            first=self.add(machine='a',cards=8)
            sibling=self.add(machine='a',cards=8)
            clock.return_value+=30
            unrelated=self.add(machine='b',cards=8)
            waiter=self.queue.enqueue(other,{'purpose':'Fixture','machine':'a','cards':8,'requested_seconds':3600,'notifications_ready':True})
            unrelated_offer=next(r['offer_id'] for r in self.queue.view(self.user)['tasks'] if r['id']==unrelated)
            clock.return_value=self.now+600
            rows={row['id']:row for row in self.queue.view(other)['tasks']}
            self.assertEqual(rows[waiter]['state'],'ready')
            self.assertEqual(next(r['offer_id'] for r in self.queue.view(self.user)['tasks'] if r['id']==unrelated),unrelated_offer)
            self.assertEqual((rows[first]['state'],rows[first]['missed_claims']),('queued',1))
            self.assertEqual((rows[sibling]['state'],rows[sibling]['missed_claims']),('queued',0))

    def test_second_timeout_cancels_and_yields_to_other_account(self):
        other=self.store.user(self.store.register('u12345679','Other','test-only-password'))
        self.queue=UnifiedQueue(self.store,['a','b'],timezone='Asia/Shanghai',missed_claim_limit=2)
        with patch('queue_unified.time.time',return_value=self.now) as clock:
            first=self.add(machine='a',cards=8)
            clock.return_value+=600
            row=self.queue.view(self.user)['tasks'][0]
            self.assertEqual((row['id'],row['missed_claims']),(first,1))
            sibling=self.add(machine='a',cards=8)
            waiter=self.queue.enqueue(other,{'purpose':'Fixture','machine':'a','cards':8,'requested_seconds':3600,'notifications_ready':True})
            clock.return_value+=600
            state=self.queue.view(self.user)
            rows={row['id']:row for row in state['tasks']}
            self.assertNotIn(first,rows)
            self.assertEqual(rows[waiter]['state'],'ready')
            self.assertEqual((rows[sibling]['state'],rows[sibling]['missed_claims']),('queued',0))
            self.assertEqual([a['kind'] for a in state['alerts']].count('missed-cancel'),1)
            with self.store.db() as db:
                self.assertEqual(db.execute("SELECT payload FROM unified_notice_events WHERE job=? AND kind='missed-cancel'",(first,)).fetchone()[0],'{"limit": 2}')

    def test_short_offer_is_not_counted_as_a_full_timeout(self):
        self.queue=UnifiedQueue(self.store,['a','b'],timezone='Asia/Shanghai',missed_claim_limit=2)
        with patch('queue_unified.time.time',return_value=self.now) as clock:
            first=self.add(machine='a',cards=8)
            with self.store.db() as db:
                db.execute('UPDATE unified_tasks SET claim_before=?,missed_claims=1 WHERE id=?',(self.now+60,first))
            clock.return_value+=601
            row=self.queue.view(self.user)['tasks'][0]
            self.assertEqual((row['id'],row['missed_claims']),(first,1))

    def test_offer_survives_restart_and_stale_offer_cannot_claim_reallocation(self):
        with patch('queue_unified.time.time', return_value=self.now):
            job=self.add(machine='a',cards=8)
            offer=self.queue.view(self.user)['tasks'][0]
        with patch('queue_unified.time.time', return_value=self.now+300):
            reopened=UnifiedQueue(self.store,['a','b'],timezone='Asia/Shanghai')
            row=reopened.view(self.user)['tasks'][0]
            self.assertEqual(row['ready_since'],offer['ready_since'])
            self.assertEqual(row['claim_before'],offer['claim_before'])
            self.assertEqual(row['offer_id'],offer['offer_id'])
        with patch('queue_unified.time.time', return_value=self.now+600):
            reopened.tick()
            new=reopened.view(self.user)['tasks'][0]
            self.assertEqual(new['missed_claims'],1)
            self.assertNotEqual(new['offer_id'],offer['offer_id'])
            with self.assertRaises(ControlError):reopened.action(self.user,job,'claim',offer['offer_id'])
            reopened.action(self.user,job,'claim',new['offer_id'])
            self.assertEqual(reopened.view(self.user)['tasks'][0]['state'],'active')

    def test_simultaneous_timeouts_yield_to_each_affected_request(self):
        with patch('queue_unified.time.time', return_value=self.now):
            a=self.add(machine='a',cards=8);b=self.add(machine='b',cards=8)
            c=self.add(machine='a',cards=8);d=self.add(machine='b',cards=8)
        with patch('queue_unified.time.time', return_value=self.now+600):
            rows=self.queue.view(self.user)['tasks']
            self.assertEqual([r['id'] for r in rows],[c,a,d,b])
            self.assertEqual([r['missed_claims'] for r in rows],[0,1,0,1])

    def test_timeout_skips_unrelated_next_offer_to_first_resource_waiter(self):
        with patch('queue_unified.time.time',return_value=self.now):
            a=self.add(machine='a',cards=8)
        with patch('queue_unified.time.time',return_value=self.now+30):
            b=self.add(machine='b',cards=8)
            c=self.add(machine='a',cards=8)
            old={r['id']:r for r in self.queue.view(self.user)['tasks']}
        with patch('queue_unified.time.time',return_value=self.now+600):
            rows=self.queue.view(self.user)['tasks']
            self.assertEqual([r['id'] for r in rows],[b,c,a])
            self.assertEqual([r['state'] for r in rows],['ready','ready','queued'])
            self.assertEqual(rows[0]['offer_id'],old[b]['offer_id'])
            self.assertEqual(rows[2]['missed_claims'],1)

    def test_short_timeout_can_still_backfill_after_yielding_to_dual_waiter(self):
        with patch('queue_unified.time.time',return_value=self.now):
            active=self.add(machine='b',cards=8,requested_seconds=3600)
            self.queue.action(self.user,active,'claim')
            missed=self.add(machine='a',cards=8,requested_seconds=60)
            waiter=self.add(machine='dual',cards=16,requested_seconds=3600)
        with patch('queue_unified.time.time',return_value=self.now+600):
            rows={r['id']:r for r in self.queue.view(self.user)['tasks']}
            self.assertLess(rows[waiter]['queue_order'],rows[missed]['queue_order'])
            self.assertEqual(rows[waiter]['state'],'queued')
            self.assertEqual(rows[missed]['state'],'ready')
            self.assertEqual(rows[missed]['missed_claims'],1)

    def test_unknown_other_release_does_not_mask_joint_resource_waiter(self):
        with patch('queue_unified.time.time',return_value=self.now):
            active=self.add(machine='b',cards=8,requested_seconds=60)
            self.queue.action(self.user,active,'claim')
            missed=self.add(machine='a',cards=8,requested_seconds=60)
            waiter=self.add(machine='dual',cards=16,requested_seconds=3600)
        with patch('queue_unified.time.time',return_value=self.now+600):
            rows={r['id']:r for r in self.queue.view(self.user)['tasks']}
            self.assertLess(rows[waiter]['queue_order'],rows[missed]['queue_order'])
            self.assertEqual(rows[active]['state'],'active')
            self.assertEqual(rows[missed]['missed_claims'],1)

    def test_claimed_work_is_not_postponed_after_ten_minutes(self):
        with patch('queue_unified.time.time', return_value=self.now):
            job=self.add(machine='a',cards=8)
            offer=self.queue.view(self.user)['tasks'][0]['offer_id']
        with patch('queue_unified.time.time', return_value=self.now+599):
            self.queue.action(self.user,job,'claim',offer)
        with patch('queue_unified.time.time', return_value=self.now+1200):
            row=self.queue.view(self.user)['tasks'][0]
            self.assertEqual(row['state'],'active')
            self.assertEqual(row['missed_claims'],0)

    def test_all_dual_totals_split_evenly_and_release_both_nodes(self):
        with patch('queue_unified.time.time', return_value=self.now):
            for total in (2, 4, 8, 16):
                with self.subTest(total=total):
                    job = self.add(machine='dual', cards=total)
                    row = self.queue.view(self.user)['tasks'][0]
                    self.assertEqual(row['total_cards'], total)
                    self.assertEqual(row['cards'], total // 2)
                    self.assertEqual(set(row['allocations']), {'a', 'b'})
                    self.assertTrue(all(len(cards) == total // 2 for cards in row['allocations'].values()))
                    self.queue.action(self.user, job, 'claim')
                    self.queue.action(self.user, job, 'finish')
                    self.assertEqual(self.queue.view(self.user)['tasks'], [])

    def test_rejects_unknown_machine_and_invalid_sizes(self):
        with patch('queue_unified.time.time', return_value=self.now):
            for data in ({'machine':'unknown'}, {'machine':[]}, {'machine':'a','cards':9},
                         {'machine':'dual','cards':3}, {'machine':'dual','cards':1},
                         {'machine':'dual','cards':True}, {'machine':'dual','cards':32}):
                with self.subTest(data=data), self.assertRaises(ControlError): self.add(**data)

    def test_old_dual_payload_and_rows_keep_sixteen_card_meaning(self):
        with patch('queue_unified.time.time', return_value=self.now):
            job = self.add(dual=True, cards=8)
            row = self.queue.view(self.user)['tasks'][0]
            self.assertEqual(row['id'], job)
            self.assertEqual(row['total_cards'], 16)
            self.assertEqual([len(v) for v in row['allocations'].values()], [8, 8])

    def test_dual_planning_avoids_busy_cards_and_keeps_four_card_groups(self):
        nodes = {'a': list(range(8)), 'b': list(range(8))}
        busy = [{'node':'a','cards':[0,1,2,3],'start':0,'end':None},
                {'node':'b','cards':[4,5,6,7],'start':0,'end':None}]
        jobs = [{'id':'dual','cards':2,'dual':True,'seconds':300}]
        row = plan(nodes, busy, jobs, 1000)[0]
        self.assertEqual(row['start'], 1000)
        self.assertTrue(set(row['allocations']['a']) <= {4,5,6,7})
        self.assertTrue(set(row['allocations']['b']) <= {0,1,2,3})
        jobs[0]['cards'] = 8
        self.assertIsNone(plan(nodes, busy, jobs, 1000)[0]['start'])

    def test_two_small_dual_jobs_do_not_overlap(self):
        nodes = {'a': list(range(8)), 'b': list(range(8))}
        jobs = [{'id':str(i),'cards':2,'dual':True,'seconds':300} for i in range(2)]
        first, second = plan(nodes, [], jobs, 1000)
        self.assertEqual([first['start'], second['start']], [1000, 1000])
        for node in nodes:
            self.assertFalse(set(first['allocations'][node]) & set(second['allocations'][node]))


if __name__ == '__main__': unittest.main()
