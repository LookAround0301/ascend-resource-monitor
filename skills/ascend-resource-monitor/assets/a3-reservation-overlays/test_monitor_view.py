"""Exercise the A3 site modules with synthetic containers and no Docker daemon."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from guard_dashboard import with_live_guard
from patch_dashboard import add_guard_panel
import process_exporter as exporter
from queue_unified_ui import HOME_JS

SITE = os.environ['A3_TEST_SITE']
A, B, C, D, E, F = (format(i, '064x') for i in range(1, 7))


def entry(name, **flags):
    return dict(container=name, employee_ids=[], last_result='已自动停止', **flags)


class GuardViewTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(Path(exporter.__file__).parent.name, SITE)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'state.json'
        entries = {
            A: entry('old', marked_at=1),
            B: entry('offline', unknown_container_interception={'attempts': 1}),
            C: entry('reused', marked_at=1),
            D: entry('exempt', marked_at=1, whitelisted=True),
            E: entry('personnel', marked_at=1, personnel_whitelisted=True),
        }
        self.original = json.dumps(dict(version=1, entries=entries)).encode()
        self.path.write_bytes(self.original)
        self.view = exporter.GuardDockerView()

    def tearDown(self):
        self.assertEqual(self.original, self.path.read_bytes())

    def refresh(self, text):
        with patch.object(subprocess, 'run', return_value=SimpleNamespace(stdout=text)) as run:
            self.view.refresh()
            self.assertTrue({'--all', '--no-trunc'}.issubset(run.call_args.args[0]))
            self.assertTrue(run.call_args.kwargs['check'])

    def live(self):
        lines = exporter.guard_metrics(self.path, self.view)
        history = [line for line in lines if line.startswith('ascend_container_guard_info{')]
        self.assertEqual(len(history), 5)
        self.assertIn('container="old"', history[0])
        self.assertIn('ascend_container_guard_docker_read_success ' + str(int(self.view.read()[1])), lines)
        return [line for line in lines if line.startswith('ascend_container_guard_live_info{')]

    def test_full_id_join_renames_exits_and_exemptions(self):
        self.refresh(f'{A}|new|running\n{B}|offline|exited\n{F}|reused|running\n'
                     f'{D}|exempt|running\n{E}|personnel|exited')
        active, exited = self.live()
        self.assertIn('container="new"', active)
        self.assertIn('container_status="running"', active)
        self.assertIn('guard_result="已自动停止"', active)
        self.assertIn('container_status="exited"', exited)

    def test_includes_tail_of_large_inventory(self):
        self.refresh(''.join(f'{i:064x}|unit-{i}|running\n' for i in range(10, 320)) + f'{B}|end|created')
        self.assertIn('container="end"', self.live()[0])

    def test_empty_success_removes_deleted_containers_only_from_live_view(self):
        self.refresh(f'{B}|offline|exited')
        self.assertEqual(len(self.live()), 1)
        self.refresh('')
        self.assertEqual(self.live(), [])
        self.assertTrue(self.view.read()[1])

    def test_no_false_rows_on_cold_failure(self):
        self.refresh('unusable')
        self.assertFalse(self.view.read()[1])
        self.assertFalse(self.live())

    def test_timeout_and_recovery(self):
        self.refresh(f'{A}|new|running')
        for error in (subprocess.TimeoutExpired('docker', 4), subprocess.CalledProcessError(1, 'docker'),
                      OSError('failed')):
            with patch.object(subprocess, 'run', side_effect=error):
                self.view.refresh()
            self.assertIn('container_status="unverified"', self.live()[0])
        self.refresh(f'{B}|offline|paused')
        self.assertIn('container_status="paused"', self.live()[0])
        self.assertEqual(len(self.live()), 1)

    def test_malformed_and_stale_results(self):
        self.refresh(f'{A}|new|running')
        self.refresh(f'{B}|offline|exited\nbad')
        self.assertIn('container="new"', self.live()[0])
        self.assertIn('container_status="unverified"', self.live()[0])
        self.refresh(f'{A}|renamed|restarting')
        with patch('time.monotonic', return_value=self.view.snapshot[2] + 45):
            self.assertIn('container_status="unverified"', self.live()[0])


class PresentationTests(unittest.TestCase):
    def test_live_table_is_idempotent_and_preserves_management_link(self):
        uid = 'ascend-101-103' if SITE == '103' else 'a3-139-140'
        doc = add_guard_panel({'uid': uid, 'panels': [{'id': 1, 'title': 'NPU', 'gridPos': {'y': 0}}]})
        if SITE == '140':
            doc = json.loads(json.dumps(doc).replace('/a5-control/guard?', '/a5-control/manage?'))
        before = copy.deepcopy(doc)
        result = with_live_guard(doc)
        self.assertEqual(doc, before)
        self.assertEqual(with_live_guard(result), result)
        self.assertEqual(result['panels'][0], doc['panels'][0])
        table = result['panels'][1]
        query = table['targets'][0]['expr']
        self.assertIn('ascend_container_guard_live_info{', query)
        self.assertIn('未知工号容器拦截', query)
        self.assertIn('$node', query)
        self.assertEqual(table['fieldConfig']['overrides'][:-1], doc['panels'][1]['fieldConfig']['overrides'])
        columns = table['transformations'][0]['options']
        self.assertEqual(columns['renameByName']['container_status'], '运行状态')
        self.assertEqual(columns['indexByName']['container_status'], 3)
        with self.assertRaises(ValueError):
            with_live_guard(dict(doc, uid='other'))

    @unittest.skipUnless(shutil.which('node'), 'Node.js required for the allocation label fixture')
    def test_card_ranges(self):
        start = HOME_JS.index('function allocationLabel(')
        end = HOME_JS.index('function renderCards(', start)
        self.assertIn("node+'：'+allocationLabel(cards)", HOME_JS)
        fixture = """const assert=require('node:assert/strict');
const state={cards_per_node:16};
let locale='zh';
""" + HOME_JS[start:end] + """
assert.equal(allocationLabel([0,1,2,3,4,5,6,7]),'0-7卡');
assert.equal(allocationLabel([8,9,10,11,12,13,14,15]),'8-15卡');
assert.equal(allocationLabel(Object.freeze([11,0,9,3,6,2,8,10,1])),'0-3、6、8-11卡');
assert.equal(allocationLabel([0,2,5]),'0、2、5');
assert.equal(allocationLabel([4]),'4');
assert.equal(allocationLabel(Array.from({length:16},(_,i)=>i)),'整机');
"""
        if SITE == '103':
            fixture += "locale='ru';assert.equal(allocationLabel([0,1,2]),'0-2');"
        subprocess.run(['node', '-'], input=fixture.encode('utf-8'), check=True, timeout=15)
