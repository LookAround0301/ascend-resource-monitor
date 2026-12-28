"""Offline checks for the A3 dashboards and storage drop-ins."""
import copy
import json
import os
import unittest

from disk_dashboard import with_disk_cards
from render_storage import render, SITES


SITE = os.environ.get('A3_TEST_SITE', '103')
UID = SITES[SITE][0]
NODES = ('node-101', 'node-103') if SITE == '103' else ('node-25-139', 'node-25-140')


def legacy():
    panels = []
    for k in range(1, 23):
        if k <= 6:
            x, y, w, h = 4 * (k - 1), 0, 4, 4
        elif k <= 18:
            x, y, w, h = (k - 7) % 2 * 12, 56 + (k - 7) // 2 * 8, 12, 8
        else:
            y, h = {19: (4, 12), 20: (36, 8), 21: (10, 20), 22: (44, 12)}[k]
            x, w = 0, 24
        title = {5: '共享盘剩余容量', 6: '共享盘使用率', 15: '本地磁盘使用率',
                 16: '共享存储可用容量', 21: '排队与资源分配', 22: '容器管控 · 持续拦截'}.get(k, str(k))
        panels.append(dict(id=k, title=title, type='stat' if k <= 6 else 'timeseries',
                           gridPos=dict(x=x, y=y, w=w, h=h),
                           datasource=dict(type='prometheus', uid='custom-source'),
                           targets=[dict(refId='A', expr='original')]))
    return dict(uid=UID, version=5, panels=panels, links=[{'title': 'manage'}])


class DiskTests(unittest.TestCase):
    def test_upgrade_and_repeat(self):
        original = legacy()
        before = copy.deepcopy(original)
        result = with_disk_cards(original)
        self.assertEqual(original, before)
        self.assertEqual(result, with_disk_cards(result))
        self.assertEqual(result['version'], 6)
        self.assertEqual(result['links'], before['links'])
        ps = {p['id']: p for p in result['panels']}
        self.assertEqual(len(ps), 25)
        self.assertEqual([p['title'] for p in ps.values() if p['gridPos']['y'] == 4],
                         [n + ' · /home' for n in NODES] +
                         ['共享 · /mnt/share', '共享 · /mnt/data_all', '共享 · /mnt/weight'])
        self.assertEqual(ps[19]['gridPos']['y'], 8)
        self.assertEqual(ps[21]['gridPos']['y'], 20)
        for k in (19, 20, 21, 22):
            self.assertEqual(ps[k]['targets'], before['panels'][k-1]['targets'])
        for k, mount in [(25, '/home'), (26, '/home'), (5, '/mnt/share'),
                         (27, '/mnt/data_all'), (6, '/mnt/weight')]:
            panel = ps[k]
            self.assertEqual(panel['datasource']['uid'], 'custom-source')
            self.assertEqual(panel['fieldConfig']['defaults']['unit'], 'percent')
            self.assertEqual(panel['fieldConfig']['defaults']['color']['mode'], 'fixed')
            self.assertEqual(panel['fieldConfig']['overrides'][0]['properties'][0]['value'], 'bytes')
            pct, free = panel['targets']
            self.assertTrue(pct['expr'].startswith('max(100 *'))
            self.assertIn('node_filesystem_free_bytes', pct['expr'])
            self.assertTrue(free['expr'].startswith('min(last_over_time('))
            for target in (pct, free):
                self.assertTrue(target['instant'])
                self.assertIn(f'mountpoint="{mount}"', target['expr'])
                self.assertIn('[90s]', target['expr'])
                self.assertTrue(target['expr'].endswith(' or vector(-1)'))
                if mount == '/home':
                    self.assertIn(f'node="{NODES[k-25]}"', target['expr'])
                else:
                    self.assertIn('|'.join(NODES), target['expr'])
        self.assertIn('node=~"$node"', ps[15]['targets'][0]['expr'])
        self.assertIn('min by (mountpoint)', ps[16]['targets'][0]['expr'])
        self.assertIn('/mnt/data_all', ps[16]['targets'][0]['expr'])

    def test_remove_only_the_old_monitor_row(self):
        dashboard = with_disk_cards(legacy())
        interim = copy.deepcopy(dashboard)
        for p in interim['panels']:
            if p['gridPos']['y'] >= 4:
                p['gridPos']['y'] += 4
        for i, title in enumerate(['监控盘使用率', '监控盘可用空间']):
            interim['panels'].append(dict(id=23+i, type='stat', title=title + ' · /mnt/data1',
                                          gridPos=dict(x=i*12, y=4, w=12, h=4)))
        result = with_disk_cards(interim)
        self.assertEqual(result['panels'], dashboard['panels'])
        self.assertNotIn('/mnt/data1', json.dumps(result))
        interim['panels'][-1]['title'] = 'unrelated panel'
        with self.assertRaises(ValueError):
            with_disk_cards(interim)

    def test_reject_foreign_or_overlapping_layouts(self):
        with self.assertRaises(ValueError):
            with_disk_cards(dict(legacy(), uid='other'))
        for field, value in [('id', 5), ('title', 'foreign'), ('gridPos', dict(x=0, y=4, w=12, h=4))]:
            dashboard = legacy()
            index = 4 if field == 'title' else 6
            dashboard['panels'][index][field] = value
            with self.assertRaises(ValueError):
                with_disk_cards(dashboard)


class StorageTests(unittest.TestCase):
    args = ('/opt/site', '/mnt/data1/monitor', '/mnt/share/example/work', '/opt/site/opt/prom/prometheus')

    def test_site_drop_ins(self):
        files = render(SITE, *self.args)
        self.assertEqual(len(files), 4)
        for path, text in files.items():
            self.assertIn('AssertPathIsMountPoint=/mnt/data1\n', text)
            self.assertIn('WorkingDirectory=/mnt/share/example\n', text)
            self.assertIn('/mnt/data1/monitor/' + UID + '/', text)
            if '-prometheus.' in path:
                self.assertIn('ExecStart=\nExecStart=/opt/site/opt/prom/prometheus ', text)
                port, days, size = (9091, '30d', '40GB') if SITE == '103' else (9090, '7d', '5GB')
                self.assertIn('--web.listen-address=127.0.0.1:' + str(port), text)
                self.assertIn('--storage.tsdb.retention.time=' + days, text)
                self.assertIn('--storage.tsdb.retention.size=' + size, text)
            elif '-grafana.' in path:
                self.assertIn('/grafana/grafana.db', text)
                self.assertIn('GF_PATHS_PLUGINS=', text)
            else:
                self.assertIn('ReadWritePaths=\n', text)
                self.assertIn('/task-queue\n', text)
                if '-proxy.' in path:
                    self.assertIn('/task-queue/queue.db', text)
                else:
                    self.assertIn('/var/lib/ascend-welink-export', text)

    def test_paths(self):
        for index, value in [(0, '/opt/site\nExecStart=bad'), (1, '/mnt/data_all/site'),
                             (1, '/mnt/data1/../test'), (2, '/mnt/share/example'),
                             (2, '/mnt/share/%u/work'), (3, '/opt/other/opt/prom/prometheus')]:
            args = list(self.args)
            args[index] = value
            with self.assertRaises(ValueError):
                render(SITE, *args)
