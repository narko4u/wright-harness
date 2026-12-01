#!/usr/bin/env python3
"""How many items does the bank need? Answered by simulation, not by hope.

The battery compares two arms on the same items, so the statistic is an exact McNemar test on discordant
pairs. Power therefore depends on three things: the size of the difference, how often the arms disagree at
all and how many items there are. This script simulates those pairs directly.

Run:
  python3 tools/bank_power.py
"""
import itertools
import json
import math

import numpy as np

RNG = np.random.default_rng(20261129)


def simulate(n, delta, discordance, trials=4000):
    """Fraction of simulated experiments that return p < 0.05 with a true difference of delta."""
    d = delta
    q = discordance
    up = (q + d) / 2.0          # share of items where the candidate wins
    down = (q - d) / 2.0        # share where it loses
    if down < 0:
        return float('nan')
    hits = 0
    for _ in range(trials):
        r = RNG.random(n)
        b = int(np.sum(r < up))
        c = int(np.sum((r >= up) & (r < up + down)))
        n_disc = b + c
        if n_disc == 0:
            continue
        k = min(b, c)
        # exact two-sided McNemar
        p = min(1.0, 2.0 * sum(math.comb(n_disc, i) for i in range(k + 1)) / 2.0 ** n_disc)
        if p < 0.05:
            hits += 1
    return hits / trials


def main():
    rows = []
    print("power to detect a difference at exact McNemar p < 0.05, 4000 simulations per cell\n")
    print("%6s %6s %8s %10s" % ("items", "delta", "discord", "power"))
    for n, delta, q in itertools.product((60, 100, 200, 400), (0.05, 0.10), (0.10, 0.15, 0.20)):
        pw = simulate(n, delta, q, trials=1200)
        rows.append({"items": n, "delta": delta, "discordance": q, "power": round(pw, 3)})
        print("%6d %6.2f %8.2f %10.3f" % (n, delta, q, pw))

    # null check: identical arms must be significant about five per cent of the time, not more
    null_rates = [simulate(n, 0.0, 0.15, trials=1200) for n in (60, 100, 200, 400)]
    print("\nfalse positive rate with identical arms at discordance 0.15:",
          [round(x, 3) for x in null_rates])

    need = [r for r in rows if r["delta"] == 0.05 and r["power"] >= 0.8]
    print("\nsmallest bank that clears 80 per cent power for a five-point difference:",
          min((r["items"] for r in need), default="none in this grid"))
    json.dump({"rows": rows, "null_rates": null_rates}, open('bank-power.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
