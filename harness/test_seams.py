"""Seam tests for the execution provider and the run key.

Run with: python3.12 test_seams.py
No model, no GPU, no network. Each check prints PASS or FAIL and the file exits non-zero on failure.
"""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_harness as lh

fails = []


def check(name, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + name + ((' ' + detail) if detail else ''))
    if not cond:
        fails.append(name)


print('sandbox auto ->', lh.set_sandbox('auto'))
check('auto picks unshare on this host', lh.SANDBOX['mode'] == 'unshare')

# Visible tests pass and fail as expected inside the isolated provider.
p, t, first, _ = lh.run_with('def f(x):\n    return x + 1\n', 'assert f(1) == 2\nassert f(2) == 3')
check('isolated provider: passing candidate scores 2/2', (p, t) == (2, 2), '%d/%d' % (p, t))

p, t, first, _ = lh.run_with('def f(x):\n    return x\n', 'assert f(1) == 2')
check('isolated provider: failing candidate scores 0/1', (p, t) == (0, 1), '%d/%d' % (p, t))

# The environment must be empty, so a key that exists outside cannot be read from inside.
probe = ('import os\n'
         'assert os.environ.get("DEEPSEEK_API_KEY") is None, "env leaked"\n'
         'assert os.environ.get("HF_TOKEN") is None, "env leaked"\n'
         'def f(x):\n    return x\n')
p, t, first, _ = lh.run_with(probe, 'assert f(1) == 1')
check('isolated provider: no inherited credentials in env', (p, t) == (1, 1), str(first))

# The vault must not be readable from inside, even though the kernel maps root to this user.
peek = ('import os\n'
        'assert not os.listdir("/home/vault"), "vault visible"\n'
        'def f(x):\n    return x\n')
p, t, first, _ = lh.run_with(peek, 'assert f(1) == 1')
check('isolated provider: vault masked', (p, t) == (1, 1), str(first))

# Timeout path stays a timeout rather than a crash.
p, t, first, _ = lh.run_with('while True:\n    pass\n', 'assert True', timeout=3)
check('isolated provider: timeout is reported', 'Timeout' in first, first[:40])

# The in-process provider still works, so the seam is genuinely swappable.
lh.set_sandbox('inproc')
p, t, _, _ = lh.run_with('def f(x):\n    return x + 1\n', 'assert f(1) == 2')
check('inproc provider: passing candidate scores 1/1', (p, t) == (1, 1), '%d/%d' % (p, t))
lh.set_sandbox('unshare')

# Run key: stable across identical configs, different when the bank changes.
fam = Path('../bank/bank-hard')
if fam.exists():
    args = types.SimpleNamespace(family='../bank/bank-hard', limit=5, start=0, samples=3,
                                 rounds=1, no_route=True, no_memory=True, prior=False,
                                 model='m', dtype='4bit', max_new=None)
    k1, f1 = lh.config_key(args, fam)
    k2, _ = lh.config_key(args, fam)
    check('run key is stable for identical config', k1 == k2, k1)
    args.limit = 6
    k3, _ = lh.config_key(args, fam)
    check('run key changes when the item set changes', k1 != k3, '%s -> %s' % (k1, k3))
    check('run key records sandbox and bank digest', 'sandbox' in f1 and 'bank' in f1)
else:
    check('bank-hard family present for key test', False, str(fam))

# Weight provenance: an edit to the weights must change the run key.
import tempfile, os
if fam.exists():
    base = types.SimpleNamespace(family='../bank/bank-hard', limit=5, start=0, samples=3,
                                 rounds=1, no_route=True, no_memory=True, prior=False,
                                 model='m', dtype='4bit', max_new=None, adapter='', model_revision='')
    k_unpinned, f_unpinned = lh.config_key(base, fam)
    check('unpinned weights are recorded, not omitted',
          f_unpinned['weights']['model_revision'] == 'unpinned' and f_unpinned['weights']['adapter'] is None)
    with tempfile.NamedTemporaryFile('wb', suffix='.safetensors', delete=False) as fh:
        fh.write(b'weights-v1' * 1000)
        w1 = fh.name
    with tempfile.NamedTemporaryFile('wb', suffix='.safetensors', delete=False) as fh:
        fh.write(b'weights-v2' * 1000)
        w2 = fh.name
    base.adapter = w1
    k_a1, f_a1 = lh.config_key(base, fam)
    base.adapter = w2
    k_a2, _ = lh.config_key(base, fam)
    check('adapter digest is recorded with byte count',
          f_a1['weights']['adapter']['bytes'] == 10000 and len(f_a1['weights']['adapter']['digest']) == 64)
    check('different weights produce a different run key', k_a1 != k_a2, '%s vs %s' % (k_a1, k_a2))
    base.model_revision = 'rev-abc'
    k_rev, f_rev = lh.config_key(base, fam)
    check('model revision joins the key', k_rev != k_a2 and f_rev['weights']['model_revision'] == 'rev-abc')
    for w in (w1, w2):
        os.unlink(w)

print('\n%d failure(s)' % len(fails))
sys.exit(1 if fails else 0)
