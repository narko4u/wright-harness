"""P-021 fixed-pool runner: sample eight, select on visible, grade all eight afterwards.

Why this exists: the general harness logs a hidden label only for the final program, so its trace cannot
reconstruct pass@8 or attempt-level ranking. This runner freezes the pool and the selection first, then
grades every candidate on hidden tests in a separate pass, so selection cannot see hidden results.

Two phases, enforced in code and on disk:

  1. sample + visible scoring + selection -> writes <out>.pool.jsonl
  2. hidden grading of the frozen pool     -> writes <out>.graded.jsonl

Phase 2 refuses to run unless phase 1 produced a complete, well-formed pool file with a selected index
for every item. No repair, no fresh generation, no routing, no cross-item memory.

Usage:
    python3.12 p021_runner.py pool --out runs/p021-a --limit 110 --pool 8
    python3.12 p021_runner.py grade --out runs/p021-a --bank-root /path/to/repo
    python3 p021_analysis.py runs/p021-a.graded.jsonl
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'harness'))

import local_harness as lh  # noqa: E402

SYSTEM = 'You are a careful Python programmer. Read the task and return one complete function.'


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def select(attempts):
    """Highest visible fraction, then shorter program, then lowest seed index. Fixed before grading."""
    return sorted(attempts, key=lambda r: (-(r['visible_passed'] / max(1, r['visible_total'])),
                                           r['code_len'], r['seed_index']))[0]['seed_index']


def _test_path(args, task, which):
    """Resolve the visible or hidden test file for a task and refuse same-file setups."""
    d = Path(args.visible_dir) if which == 'visible' else Path(args.hidden_dir)
    return d / Path(task['tests']).name


def _guard_split(args):
    """A test set cannot be its own holdout. Refuse before any sample is taken."""
    vd, hd = Path(args.visible_dir).resolve(), Path(args.hidden_dir).resolve()
    if vd == hd:
        print('refusing: visible and hidden resolve to the same directory (%s)' % vd)
        return False
    if not vd.is_dir() or not hd.is_dir():
        print('refusing: missing visible or hidden test directory')
        return False
    return True


def pool(args):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not _guard_split(args):
        return 2
    fam = Path(args.family_dir) if args.family_dir else Path(args.bank_root) / 'bank' / args.family
    tasks = json.loads((fam / 'family.json').read_text())['tasks'][:args.limit]
    tok = AutoTokenizer.from_pretrained(args.model, revision=args.revision or None)
    model = AutoModelForCausalLM.from_pretrained(args.model, revision=args.revision or None,
                                                  device_map={'': 0}, dtype=torch.float16).eval()
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter).eval()

    prov = lh.weight_provenance(argparse.Namespace(model=args.model,
                                                   model_revision=args.revision or '',
                                                   adapter=args.adapter or ''))
    out = open(args.out + '.pool.jsonl', 'w')
    for t in tasks:
        entry = t.get('entry', t['id'])
        tests_src = _test_path(args, t, 'visible').read_text()
        user = 'Task: %s\n\nDefine exactly the function named %s.' % (t['spec'], entry)
        prompt = lh.chat(SYSTEM, user)
        attempts = []
        for k in range(args.pool):
            text = lh.gen(model, tok, prompt, max_new=args.max_new, temperature=args.temperature,
                          seed=args.seed_base + k)
            code = lh.extract(text)
            p, tot, first, _ = lh.run_with(code, tests_src)
            attempts.append({'task': t['id'], 'seed_index': k, 'seed': args.seed_base + k,
                             'visible_passed': p, 'visible_total': tot,
                             'first_failure': first[:120], 'code_len': len(code),
                             'code_sha': sha(code), 'code': code})
        sel = select(attempts)
        for a in attempts:
            a['selected'] = (a['seed_index'] == sel)
            a['weights'] = prov
        out.write(json.dumps({'kind': 'item', 'task': t['id'], 'selected': sel,
                              'attempts': attempts}) + '\n')
        out.flush()
        print('%s selected %d (%d/%d visible)' % (t['id'], sel, attempts[sel]['visible_passed'],
                                                  attempts[sel]['visible_total']), flush=True)
    out.close()
    print('pool written to %s.pool.jsonl (%d items)' % (args.out, len(tasks)))
    return 0


def grade(args):
    pool_path = Path(args.out + '.pool.jsonl')
    if not pool_path.exists():
        print('refusing to grade: no pool file at %s' % pool_path)
        return 2
    fam = Path(args.family_dir) if args.family_dir else Path(args.bank_root) / 'bank' / args.family
    tasks = {t['id']: t for t in json.loads((fam / 'family.json').read_text())['tasks']}

    if not _guard_split(args):
        return 2
    items = [json.loads(line) for line in pool_path.read_text().splitlines() if line.strip()]
    bad = [it['task'] for it in items if len(it['attempts']) != args.pool
           or sum(1 for a in it['attempts'] if a['selected']) != 1]
    if bad:
        print('refusing to grade: incomplete or ambiguous items: %s' % ', '.join(bad[:10]))
        return 2

    out = open(args.out + '.graded.jsonl', 'w')
    for it in items:
        t = tasks[it['task']]
        flags = []
        for a in it['attempts']:
            hidden = lh.graded(a['code'], _test_path(args, t, 'hidden')) if a['code'].strip() else False
            flags.append(bool(hidden))
            row = {k: a[k] for k in ('task', 'seed_index', 'seed', 'visible_passed', 'visible_total',
                                     'code_len', 'code_sha', 'selected')}
            row.update({'hidden_pass': bool(hidden), 'weights': a.get('weights')})
            out.write(json.dumps(row) + '\n')
        out.flush()
        sel = it['selected']
        print('%s selected_hidden=%s oracle=%s' % (it['task'], flags[sel], any(flags)), flush=True)
    out.close()
    print('graded rows written to %s.graded.jsonl' % args.out)
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('pool')
    p.add_argument('--out', required=True)
    p.add_argument('--bank-root', default='')
    p.add_argument('--family', default='bank-hard')
    p.add_argument('--family-dir', default='', help='absolute path to a family directory; overrides bank-root')
    p.add_argument('--visible-dir', required=True, help='directory holding the visible tests the selector may use')
    p.add_argument('--hidden-dir', required=True, help='directory holding held-out tests, never shown to selection')
    p.add_argument('--limit', type=int, default=110)
    p.add_argument('--pool', type=int, default=8)
    p.add_argument('--seed-base', type=int, default=1000)
    p.add_argument('--temperature', type=float, default=0.85)
    p.add_argument('--max-new', type=int, default=320)
    p.add_argument('--model', default='Qwen/Qwen3-4B-Instruct-2507')
    p.add_argument('--revision', default='')
    p.add_argument('--adapter', default='')
    p.set_defaults(func=pool)

    g = sub.add_parser('grade')
    g.add_argument('--out', required=True)
    g.add_argument('--bank-root', default='')
    g.add_argument('--family', default='bank-hard')
    g.add_argument('--family-dir', default='')
    g.add_argument('--visible-dir', required=True)
    g.add_argument('--hidden-dir', required=True)
    g.add_argument('--pool', type=int, default=8)
    g.set_defaults(func=grade)

    a = ap.parse_args()
    return a.func(a)


if __name__ == '__main__':
    sys.exit(main())
