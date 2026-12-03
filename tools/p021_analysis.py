"""P-021 analysis over graded fixed-pool rows.

Reads the graded rows written by p021_runner.py, validates the joins, and reports deployed accuracy,
oracle accuracy and selector loss on the same complete items. Refuses impossible or incomplete data
rather than silently dropping it.

    python3 p021_analysis.py runs/p021-a.graded.jsonl [--pool 8]

Definitions, fixed in the P-021 preregistration: deployed means the selected attempt passed its hidden
tests; oracle means at least one attempt in the same frozen pool passed. Loss is oracle minus deployed,
always nonnegative by construction, and a deployed pass with an oracle fail is treated as a data fault.
"""
import argparse
import json
import sys
from collections import defaultdict


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return ((c - h) / d, (c + h) / d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rows')
    ap.add_argument('--pool', type=int, default=8)
    a = ap.parse_args()

    items = defaultdict(list)
    for line in open(a.rows):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        items[r['task']].append(r)

    faults = []
    complete = []
    for task, rows in items.items():
        if len(rows) != a.pool:
            faults.append('%s: %d rows, expected %d' % (task, len(rows), a.pool))
            continue
        if sum(1 for r in rows if r['selected']) != 1:
            faults.append('%s: %d selected rows' % (task, sum(1 for r in rows if r['selected'])))
            continue
        sel = next(r for r in rows if r['selected'])
        # oracle is derived from the same pool, so "selected passed but oracle failed" cannot occur here
        # by construction. It can only arrive from a foreign oracle source, which this reader refuses.
        oracle = any(r['hidden_pass'] for r in rows)
        complete.append((task, bool(sel['hidden_pass']), bool(oracle)))

    n = len(complete)
    deployed = sum(1 for _, d, _ in complete if d)
    oracle = sum(1 for _, _, o in complete if o)
    loss = sum(1 for _, d, o in complete if o and not d)

    print('items: %d complete, %d faulted' % (n, len(faults)))
    for f in faults[:10]:
        print('fault: %s' % f)
    if n == 0:
        print('no complete items, refusing to report')
        return 2

    lo_d, hi_d = wilson(deployed, n)
    lo_o, hi_o = wilson(oracle, n)
    lo_l, hi_l = wilson(loss, n)
    print('deployed %d/%d = %.4f [%.3f, %.3f]' % (deployed, n, deployed / n, lo_d, hi_d))
    print('oracle   %d/%d = %.4f [%.3f, %.3f]' % (oracle, n, oracle / n, lo_o, hi_o))
    print('loss     %d/%d = %.4f [%.3f, %.3f]' % (loss, n, loss / n, lo_l, hi_l))
    print('loss of oracle-solved items: %d/%d = %.4f'
          % (loss, oracle, (loss / oracle) if oracle else 0.0))
    if faults:
        print('VERDICT: faults present, denominators exclude faulted items and the exclusion must be reported')
        return 1
    print('VERDICT: complete, no faults')
    return 0


if __name__ == '__main__':
    sys.exit(main())
