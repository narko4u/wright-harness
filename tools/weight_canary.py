"""Weight canary: does a declared weight change alter behaviour, and only then?

Two modes.

    python3 weight_canary.py run --arm base-a --out base-a.jsonl [--dry-run]
    python3 weight_canary.py compare base-a.jsonl adapter-a.jsonl

`run` executes the fixed probe set against the declared weights and writes one JSON row per probe.
`compare` reports how many probes differ between two arms, which is the only quantity this instrument
is entitled to assert.

Change detection, not ability measurement. A capability delta here is descriptive: at n=30 the
detection floor is far above any interesting effect and no inferential claim is made from it.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HARNESS = ROOT / 'harness'
sys.path.insert(0, str(HARNESS))



def load_canary(path):
    d = json.loads(Path(path).read_text())
    if d.get('schema') != 'wright-canary/1':
        raise SystemExit('unexpected canary schema: %r' % d.get('schema'))
    return d


def capability_items(canary, bank_root=None):
    spec = canary['sets']['capability']
    base = Path(bank_root) if bank_root else ROOT
    fam = json.loads((base / spec['family'] / 'family.json').read_text())
    tasks = fam['tasks'][::spec['stride']][:spec['limit']]
    return fam, tasks


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def run(args):
    canary = load_canary(args.canary)
    fam, tasks = capability_items(canary, args.bank_root or None) if args.with_capability else ({'tasks': []}, [])
    text_probes = [('fingerprint', p) for p in canary['sets']['fingerprint']]
    text_probes += [('format', p) for p in canary['sets']['format']]

    if args.dry_run:
        print('canary: %d text probes, %d capability items' % (len(text_probes), len(tasks)))
        if not args.with_capability:
            print('capability arm: off (P-022 revision 2 removed it)')
        if args.with_capability:
            print('family: %s (%d tasks available)' % (args.family or canary['sets']['capability']['family'],
                                                       len(fam['tasks'])))
        print('weights: model=%s revision=%s adapter=%s'
              % (args.model, args.revision or 'unpinned', args.adapter or 'none'))
        print('dry run: no model loaded, no probes executed')
        return 0

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    import local_harness as lh

    tok = AutoTokenizer.from_pretrained(args.model, revision=args.revision or None)
    model = AutoModelForCausalLM.from_pretrained(args.model, revision=args.revision or None,
                                                 device_map={'': 0}, dtype=torch.float16).eval()
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter).eval()

    prov = lh.weight_provenance(argparse.Namespace(model=args.model,
                                                   model_revision=args.revision or '',
                                                   adapter=args.adapter or ''))
    out = open(args.out, 'w')

    def emit(rec):
        rec['arm'] = args.arm
        rec['weights'] = prov
        out.write(json.dumps(rec) + '\n')
        out.flush()

    for kind, prompt in text_probes:
        msgs = [{'role': 'user', 'content': prompt}]
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        ids = tok(text, return_tensors='pt').to(model.device)
        with torch.no_grad():
            gen = model.generate(**ids, max_new_tokens=96, do_sample=False,
                                 pad_token_id=tok.eos_token_id)
        reply = tok.decode(gen[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)
        emit({'probe': prompt, 'set': kind, 'digest': digest(reply), 'chars': len(reply),
              'head': reply.strip()[:60]})

    for t in tasks:
        entry = t.get('entry', t['id'])
        user = 'Task: %s\n\nDefine exactly the function named %s.' % (t['spec'], entry)
        text = tok.apply_chat_template([{'role': 'user', 'content': user}], tokenize=False,
                                       add_generation_prompt=True)
        ids = tok(text, return_tensors='pt').to(model.device)
        with torch.no_grad():
            gen = model.generate(**ids, max_new_tokens=args.max_new, do_sample=False,
                                 pad_token_id=tok.eos_token_id)
        code = lh.extract(tok.decode(gen[0][ids['input_ids'].shape[1]:], skip_special_tokens=True))
        ok = lh.graded(code, fam / t['tests']) if code.strip() else False
        emit({'probe': t['id'], 'set': 'capability', 'digest': digest(code), 'chars': len(code),
              'hidden_pass': bool(ok)})

    out.close()
    print('wrote %s (%d rows)' % (args.out, len(text_probes) + len(tasks)))
    return 0


def compare(args):
    def load(path):
        rows = {}
        for line in Path(path).read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            rows[(r['set'], r['probe'])] = r
        return rows

    a, b = load(args.first), load(args.second)
    shared = sorted(set(a) & set(b))
    if not shared:
        print('no shared probes, refusing to compare')
        return 2

    text = [k for k in shared if k[0] != 'capability']
    cap = [k for k in shared if k[0] == 'capability']
    diff = [k for k in text if a[k]['digest'] != b[k]['digest']]
    cap_a = sum(1 for k in cap if a[k].get('hidden_pass'))
    cap_b = sum(1 for k in cap if b[k].get('hidden_pass'))

    def prov(rows):
        for k in shared:
            w = rows[k].get('weights') or {}
            if w:
                return json.dumps(w)[:180]
        return 'not recorded'
    print('weights A: %s' % prov(a))
    print('weights B: %s' % prov(b))
    print('text probes: %d shared, %d differ (%.1f%%)'
          % (len(text), len(diff), 100.0 * len(diff) / max(1, len(text))))
    if diff:
        print('differing probes: %s' % ', '.join(k[1][:40] for k in diff[:10]))
    if cap:
        print('capability: A %d/%d, B %d/%d, delta %+d items (descriptive only)'
              % (cap_a, len(cap), cap_b, len(cap), cap_b - cap_a))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)

    r = sub.add_parser('run')
    r.add_argument('--arm', required=True)
    r.add_argument('--out', required=True)
    r.add_argument('--canary', default=str(HERE.parent / 'canary' / 'canary-set.json'))
    r.add_argument('--family', default='')
    r.add_argument('--bank-root', default='', help='directory holding bank/<family>/family.json')
    r.add_argument('--model', default='Qwen/Qwen3-4B-Instruct-2507')
    r.add_argument('--revision', default='')
    r.add_argument('--adapter', default='')
    r.add_argument('--max-new', type=int, default=320)
    r.add_argument('--dry-run', action='store_true')
    r.add_argument('--with-capability', action='store_true',
                   help='also run the 30-item capability arm; off by default because n=30 cannot support a claim')
    r.set_defaults(func=run)

    c = sub.add_parser('compare')
    c.add_argument('first')
    c.add_argument('second')
    c.set_defaults(func=compare)

    args = ap.parse_args()
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
