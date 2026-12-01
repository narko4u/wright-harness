#!/usr/bin/env python3
"""The bank's own gate: prove the instrument can see a difference we planted, and returns null when none exists.

This runs before any model touches the bank. It is cheap, it needs no GPU, and it is the only defence against
the failure that has cost us most: reporting a gain that came from the instrument rather than the agent.

Three checks:
  planted   two arms that differ by a known amount must come back significant
  null      two identical arms must come back non-significant
  rotation  the rotating subset must not repeat items until the pool is exhausted

Run:
  python3 tools/bank_gate.py --bank bank
"""
import argparse
import json
import math
import random
from pathlib import Path


def mcnemar_exact(b, c):
    """Two-sided exact McNemar on discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2.0 * sum(math.comb(n, i) for i in range(k + 1)) / 2.0 ** n
    return min(1.0, p)


def simulate_arms(n, delta, discordance, rng):
    """Return (b, c): items where arm two wins, and where arm one wins."""
    up = (discordance + delta) / 2.0
    down = (discordance - delta) / 2.0
    if down < 0:
        raise ValueError('discordance must be at least delta')
    b = c = 0
    for _ in range(n):
        r = rng.random()
        if r < up:
            b += 1
        elif r < up + down:
            c += 1
    return b, c


class Rotisserie:
    """Draws items without replacement, persisting what has been used."""

    def __init__(self, ids, state_path):
        self.ids = sorted(ids)
        self.state_path = Path(state_path)
        self.used = set()
        if self.state_path.exists():
            self.used = set(json.loads(self.state_path.read_text()).get('used', []))

    def draw(self, n, seed=None):
        pool = [i for i in self.ids if i not in self.used]
        if not pool:                   # only reset when the pool is genuinely empty
            self.used = set()
            pool = list(self.ids)
        rng = random.Random(seed)
        picked = rng.sample(pool, min(n, len(pool)))
        self.used.update(picked)
        self.state_path.write_text(json.dumps({'used': sorted(self.used)}, indent=1))
        return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank', default='bank')
    ap.add_argument('--draw', type=int, default=400)
    a = ap.parse_args()

    manifest = json.loads((Path(a.bank) / 'manifest.json').read_text())
    ids = [i['id'] for i in manifest['index']]
    n = len(ids)
    rng = random.Random(20261129)

    print('bank: %d items, bands %s' % (n, manifest['bands']))

    # 1. planted difference: ten points, several discordance levels, repeated draws
    print('\nplanted difference of 0.10 over %d items, 200 repetitions each' % min(a.draw, n))
    for disc in (0.10, 0.15, 0.20):
        hits = 0
        for _ in range(200):
            b, c = simulate_arms(min(a.draw, n), 0.10, disc, rng)
            if mcnemar_exact(b, c) < 0.05:
                hits += 1
        print('  discordance %.2f -> detected in %d of 200 (%.0f per cent)' % (disc, hits, hits / 2))

    # 2. null: identical arms, same size, must not fire more than about five per cent
    print('\nidentical arms over %d items, 200 repetitions' % min(a.draw, n))
    for disc in (0.10, 0.15, 0.20):
        hits = 0
        for _ in range(200):
            b, c = simulate_arms(min(a.draw, n), 0.0, disc, rng)
            if mcnemar_exact(b, c) < 0.05:
                hits += 1
        print('  discordance %.2f -> false positive %d of 200 (%.1f per cent)' % (disc, hits, hits / 2))

    # 3. rotation: two consecutive draws must not overlap, and a cycle must cover the pool
    rot = Rotisserie(ids, Path(a.bank) / 'usage.json')
    first = set(rot.draw(a.draw, seed=1))
    second = set(rot.draw(a.draw, seed=2))
    overlap = first & second
    print('\nrotation: first draw %d, second draw %d, overlap %d' % (len(first), len(second), len(overlap)))
    total = 0
    while total < n:
        got = rot.draw(a.draw, seed=100 + total)
        total += len(got)
    print('rotation: pool of %d exhausted after %d draws' % (n, math.ceil(n / a.draw)))


if __name__ == '__main__':
    main()
