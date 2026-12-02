import glob
import json
import os
import shutil
import subprocess
import sys

WORK = '/kaggle/working'


def find_dataset():
    for pat in ('/kaggle/input/wright-harness',
                '/kaggle/input/datasets/*/wright-harness',
                '/kaggle/input/*wright-harness*'):
        for p in glob.glob(pat):
            if os.path.isdir(os.path.join(p, 'families')):
                return p
    hits = glob.glob('/kaggle/input/**/bank-hard', recursive=True)
    return os.path.dirname(os.path.dirname(hits[0])) if hits else None


ds = find_dataset()
print('dataset:', ds, flush=True)
assert ds, 'wright-harness dataset not mounted'

for name in ('tools', 'families'):
    dst = os.path.join(WORK, name)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(ds, name), dst)

rc = subprocess.call([sys.executable, '-m', 'pip', 'install', '-U', 'bitsandbytes>=0.46.1', 'accelerate'])
print('pip rc', rc, flush=True)
probe = subprocess.run([sys.executable, '-c', 'import bitsandbytes as b; print("bnb", b.__version__)'],
                       capture_output=True, text=True)
print('probe rc', probe.returncode, probe.stdout.strip(), probe.stderr.strip()[-400:], flush=True)
extra = []
if probe.returncode != 0:
    print('bnb unavailable, falling back to fp16', flush=True)
    extra = ['--dtype', 'fp16']
out = os.path.join(WORK, 'w110-control.json')
cmd = [sys.executable, 'tools/local_harness.py',
       '--family', 'families/bank-hard',
       '--limit', '110',
       '--samples', '3',
       '--rounds', '1',
       '--no-route',
       '--no-memory',
       '--max-seconds-per-task', '240',
       '--out', out] + extra
print(' '.join(cmd), flush=True)
log = open(os.path.join(WORK, 'run.log'), 'w')
rc = subprocess.call(cmd, cwd=WORK, stdout=log, stderr=subprocess.STDOUT)
log.close()
print('exit', rc, flush=True)
print(open(os.path.join(WORK, 'run.log')).read()[-3000:], flush=True)

if os.path.exists(out):
    d = json.load(open(out))
    print(json.dumps({k: v for k, v in d.items() if k != 'results'}, indent=2), flush=True)
    shutil.copy(out, os.path.join(WORK, 'result.json'))
