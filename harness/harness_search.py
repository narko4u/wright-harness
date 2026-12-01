#!/usr/bin/env python3
"""Harness search runner, modelled on the mechanics of karpathy/autoresearch.

What is copied: one editable surface, a fixed wall-clock budget per candidate, one metric, an
append-only results log, keep or discard against the incumbent, and resume safety.

What is not copied: the search never sees the validation slice. Candidates are scored on the search
slice only. Promotion is a separate run on items the search has never touched.

A candidate is a JSON policy file:
  {"name": "cand-001", "samples": 8, "rounds": 2, "memory": false, "prior": false}

Usage:
  python3 tools/harness_search.py --queue runs/search/queue --budget 600
  python3 tools/harness_search.py --queue runs/search/queue --budget 600 --dry-run
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / 'runs' / 'rsi'
RESULTS = STATE / 'results.tsv'
HARNESS = ROOT / 'tools' / 'local_harness.py'
TSV_HEADER = 'at\tcandidate\tkey\tscore\tseconds\tkept\tstatus\n'


def key_of(policy):
    keys = ('samples', 'rounds', 'memory', 'prior', 'max_new', 'model')
    return hashlib.sha256(json.dumps({k: policy.get(k) for k in keys}, sort_keys=True).encode()).hexdigest()[:16]


def load_results(path):
    if not path.exists():
        return {}
    done = {}
    for line in path.read_text().splitlines()[1:]:
        parts = line.split('\t')
        if len(parts) >= 3 and parts[6] == 'ok':
            done[parts[2]] = float(parts[3])
    return done


def best_score(done):
    return max(done.values()) if done else 0.0


def append(row, path):
    new = not path.exists()
    with path.open('a') as fh:
        if new:
            fh.write(TSV_HEADER)
        fh.write('\t'.join(str(x) for x in row) + '\n')


def simulate(policy):
    """Deterministic stand-in for a harness run, used only to test the bookkeeping."""
    h = int(key_of(policy), 16)
    base = 0.1182
    gain = ((h % 97) / 97.0) * 0.06
    return min(0.95, base + gain)


def run_candidate(policy, args):
    out = ROOT / 'runs' / 'search' / ('%s.json' % policy['name'])
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(HARNESS),
           '--family', args.family, '--start', str(args.start), '--limit', str(args.limit),
           '--samples', str(policy.get('samples', 8)), '--rounds', str(policy.get('rounds', 1)),
           '--max-seconds-per-task', str(args.per_task), '--out', str(out)]
    if not policy.get('memory', False):
        cmd.append('--no-memory')
    if policy.get('prior', False):
        cmd.append('--prior')
    if policy.get('model'):
        cmd += ['--model', policy['model']]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=args.budget)
    except subprocess.TimeoutExpired:
        return None, round(time.time() - t0, 1), 'timeout'
    secs = round(time.time() - t0, 1)
    if r.returncode != 0 or not out.exists():
        return None, secs, 'error:%d' % r.returncode
    return json.loads(out.read_text()).get('acc'), secs, 'ok'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--queue', default=str(ROOT / 'runs' / 'search' / 'queue'))
    ap.add_argument('--family', default='families/bank-hard')
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--limit', type=int, default=20, help='search slice only, never the validation slice')
    ap.add_argument('--budget', type=int, default=600, help='wall clock seconds per candidate')
    ap.add_argument('--per-task', type=float, default=120.0)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--results', default=str(RESULTS))
    a = ap.parse_args()

    STATE.mkdir(parents=True, exist_ok=True)
    queue = sorted(Path(a.queue).glob('*.json'))
    if not queue:
        print('queue empty:', a.queue)
        return 0

    results_path = Path(a.results)
    results_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_results(results_path)
    best = best_score(done)
    print('resume: %d candidates already scored, best %.4f' % (len(done), best))

    for path in queue:
        policy = json.loads(path.read_text())
        k = key_of(policy)
        if k in done:
            print('%-14s skip, already scored %.4f' % (policy.get('name'), done[k]))
            continue
        if a.dry_run:
            score, secs, status = simulate(policy), 1.0, 'ok'
        else:
            score, secs, status = run_candidate(policy, a)
        kept = 0
        if score is not None and score > best:
            kept = 1
            best = score
        append([time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), policy.get('name'), k,
                '' if score is None else round(score, 4), secs, kept, status], results_path)
        print('%-14s score %s in %ss  kept=%d  best %.4f  (%s)'
              % (policy.get('name'), 'n/a' if score is None else '%.4f' % score, secs, kept, best, status))
    print('results:', results_path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
