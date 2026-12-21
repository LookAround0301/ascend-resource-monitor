"""Validate the monitor, queue runtimes, reservation CLI and Windows packages."""
import json
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills/ascend-resource-monitor'

def check_queue_suites():
    # The A3 and A5 sites implement different reservation contracts in modules
    # with identical names. They must not share Python's module cache.
    tests = SKILL / 'scripts/tests'
    runtime = SKILL / 'assets/runtime'
    modules = sorted(p.stem for p in tests.glob('test*.py'))
    for a3 in (True, False):
        names = [name for name in modules if name.startswith('test_a3_') == a3]
        env = os.environ.copy()
        if a3:
            env['QUEUE_TEST_RUNTIME'] = str(SKILL / 'assets/a3-reservation-overlays/103')
        else:
            env['QUEUE_TEST_RUNTIME'] = str(runtime)
        env['PYTHONPATH'] = os.pathsep.join(filter(None, (str(tests), str(runtime), env.get('PYTHONPATH'))))
        subprocess.run([sys.executable, '-m', 'unittest', '-v', *names], check=True, cwd=ROOT, env=env)


def main():
    for path in (ROOT / 'skills').rglob('*.py'):
        compile(path.read_text(encoding='utf-8-sig'), str(path), 'exec')
    for path in ROOT.rglob('*.json'):
        if not any(part in {'.git','dist','.venv'} for part in path.parts):
            json.loads(path.read_text(encoding='utf-8-sig'))
    check_queue_suites()
    subprocess.run([sys.executable, str(ROOT / 'tools/check_reservations.py')], check=True, cwd=ROOT)
    if importlib.util.find_spec('aiohttp') is not None:
        subprocess.run([sys.executable,'-m','unittest','discover','-s',str(SKILL/'assets/welink-hub/tests'),'-v'],check=True,cwd=ROOT)
    else:
        print('Skipping optional messaging hub tests: aiohttp is not installed',flush=True)
    with tempfile.TemporaryDirectory(prefix='ascend-monitor-check-') as temporary:
        builder = str(SKILL/'scripts/build_windows_package.py')
        subprocess.run([sys.executable,builder,'--mode','wizard','--output',temporary],check=True)
        subprocess.run([sys.executable,builder,'--mode','client','--config',str(ROOT/'examples/deployment.example.json'),'--output',temporary],check=True)
        if os.name == 'nt' and shutil.which('powershell.exe'):
            wizard = Path(temporary)/'ascend-monitor-setup/wizard.ps1'
            subprocess.run(['powershell.exe','-NoProfile','-STA','-ExecutionPolicy','Bypass','-File',str(wizard),'-SelfTest'],check=True)
            # Paths are parameters rather than interpolated PowerShell source.
            subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/check-powershell.ps1'),'-Directory',str(wizard.parent)],check=True)
            subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'tools/test-credentials.ps1'),'-WindowsAssets',str(wizard.parent)],check=True)
    print('Repository checks passed')

if __name__ == '__main__':
    main()
