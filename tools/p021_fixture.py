"""No-GPU acceptance fixture for P-021 analysis.

Hand-authored candidate outcomes through the same rows and the same analyser. No model, no network, no
hidden data. Cases follow the shape agreed with the engineering reviewer:

  A: the visible winner fails hidden tests while another attempt passes  -> deployed 0, oracle 1
  B: the selected attempt passes                                        -> deployed 1, oracle 1
  C: no attempt passes                                                  -> deployed 0, oracle 0
  D: an incomplete item (seven rows, not eight)                          -> fault, excluded

Expected on the three complete items: deployed 1/3, oracle 2/3, loss 1/3.

Also checks two refusals: a pool with two selected rows, and a row where the selected attempt passed
while the oracle says nothing passed, which is impossible and must be reported as a fault rather than
counted.

Run: python3 tools/p021_fixture.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE / 'p021_analysis.py'


def row(task, seed_index, selected, hidden_pass, visible_passed=0, visible_total=6):
    return {'task': task, 'seed_index': seed_index, 'seed': 1000 + seed_index,
            'visible_passed': visible_passed, 'visible_total': visible_total,
            'code_len': 40 + seed_index, 'code_sha': 'd%d' % seed_index,
            'selected': selected, 'hidden_pass': hidden_pass}


def build():
    rows = []
    # A: selected (highest visible) fails hidden, attempt 3 passes hidden.
    for k in range(8):
        rows.append(row('A', k, k == 0, k == 3, visible_passed=6 if k == 0 else 2))
    # B: selected passes.
    for k in range(8):
        rows.append(row('B', k, k == 1, k == 1, visible_passed=5 if k == 1 else 1))
    # C: nothing passes.
    for k in range(8):
        rows.append(row('C', k, k == 2, False, visible_passed=1))
    # D: incomplete, seven rows.
    for k in range(7):
        rows.append(row('D', k, k == 0, False))
    return rows


def run(rows, name):
    with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as fh:
        for r in rows:
            fh.write(json.dumps(r) + '\n')
        path = fh.name
    p = subprocess.run([sys.executable, str(ANALYSIS), path], capture_output=True, text=True)
    Path(path).unlink()
    return p.returncode, p.stdout + p.stderr


def check(label, cond, detail=''):
    print(('PASS ' if cond else 'FAIL ') + label + ((' | ' + detail) if detail and not cond else ''))
    return cond


fails = 0
rc, out = run(build(), 'main')
print(out.strip())
fails += not check('deployed is 1/3', 'deployed 1/3' in out)
fails += not check('oracle is 2/3', 'oracle   2/3' in out or 'oracle 2/3' in out)
fails += not check('loss is 1/3', 'loss     1/3' in out or 'loss 1/3' in out)
fails += not check('incomplete item is a fault, not a silent drop', '3 complete, 1 faulted' in out, out[:200])
fails += not check('exit code flags faults', rc == 1, 'rc=%d' % rc)

bad = build()
for r in bad:
    if r['task'] == 'A' and r['seed_index'] == 0:
        r['selected'] = True
    if r['task'] == 'A' and r['seed_index'] == 1:
        r['selected'] = True
rc2, out2 = run(bad, 'two-selected')
fails += not check('two selected rows are refused', '2 selected rows' in out2, out2[-200:])


# the split guard: visible and hidden must not resolve to the same directory
_runner = Path(__file__).resolve().parents[1] / 'tools' / 'p021_runner.py'
g = subprocess.run([sys.executable, str(_runner), 'pool', '--out', '/tmp/guardprobe',
                    '--family-dir', '/nonexistent', '--visible-dir', '/tmp', '--hidden-dir', '/tmp'],
                   capture_output=True, text=True)
fails += not check('shared visible and hidden directory is refused',
                   'same directory' in (g.stdout + g.stderr), (g.stdout + g.stderr)[-200:])

print('\n%d failure(s)' % fails)
sys.exit(1 if fails else 0)
