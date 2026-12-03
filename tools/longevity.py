"""Longevity check for a fine-tune: does the adapter keep what the base had?

Two arms, same items, first-success-index rows. Reports pass@k for each arm on a common item set,
the paired gains and losses, and whether any regression exceeds the pre-declared floor.

Usage:
    python3 longevity.py base.jsonl adapter.jsonl [--floor 0.05]

Exit code 0 when no item set regressed beyond the floor, 1 when it did, 2 on bad input.
Nothing here trains or loads a model. It reads artefacts.
"""
import argparse
import json
import sys


def load(path):
    rows = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            rows[r['id']] = r.get('solved_at')
    return rows


def pass_at_k(rows, k):
    vals = [v for v in rows.values() if v is not None and v < k]
    return len(vals), len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('adapter')
    ap.add_argument('--floor', type=float, default=0.05,
                    help='smallest pass@k drop, in fraction of items, that counts as a regression')
    a = ap.parse_args()

    b, c = load(a.base), load(a.adapter)
    common = sorted(set(b) & set(c))
    if not common:
        print('no shared items, refusing to compare')
        return 2
    b = {i: b[i] for i in common}
    c = {i: c[i] for i in common}

    print('items: %d shared (base %d, adapter %d)' % (len(common), len(b), len(c)))
    regressed = []
    for k in (1, 3, 8):
        bp, n = pass_at_k(b, k)
        cp, _ = pass_at_k(c, k)
        delta = (cp - bp) / n
        print('pass@%d: base %d/%d = %.4f | adapter %d/%d = %.4f | delta %+.4f'
              % (k, bp, n, bp / n, cp, n, cp / n, delta))
        if delta < -a.floor:
            regressed.append((k, delta))

    gains = [i for i in common if (b[i] is None or b[i] >= 8) and c[i] is not None and c[i] < 8]
    losses = [i for i in common if b[i] is not None and b[i] < 8 and (c[i] is None or c[i] >= 8)]
    print('solved by adapter only: %d | solved by base only: %d' % (len(gains), len(losses)))
    if losses:
        print('regressed items: %s' % ', '.join(sorted(losses)[:20]))

    if regressed:
        print('VERDICT: regression beyond floor at %s' % ', '.join('k=%d (%+.3f)' % r for r in regressed))
        return 1
    print('VERDICT: no pass@k regression beyond %.2f on the shared item set' % a.floor)
    return 0


if __name__ == '__main__':
    sys.exit(main())
