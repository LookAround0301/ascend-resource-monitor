"""Run each site with its own imports, including modules shared with the base runtime."""
import os
from pathlib import Path
import subprocess
import sys
import unittest


class SiteReservationTests(unittest.TestCase):
    def test_a3_reservations(self):
        assets = Path(__file__).resolve().parents[2] / 'assets'
        sites = assets / 'a3-reservation-overlays'
        for site in ('103', '140'):
            with self.subTest(site=site):
                # Same module names, different site policies. Never share sys.modules.
                paths = [str(sites / site), str(assets / 'runtime')]
                if os.environ.get('PYTHONPATH'):
                    paths.append(os.environ['PYTHONPATH'])
                env = dict(os.environ, PYTHONPATH=os.pathsep.join(paths), A3_TEST_SITE=site)
                modules = ['test_reservations', 'test_monitor_view', 'test_disk_view']
                if site == '140':
                    modules.append('test_roster_split')
                subprocess.run([sys.executable, '-m', 'unittest', '-v', *modules],
                               cwd=sites, env=env, check=True)
