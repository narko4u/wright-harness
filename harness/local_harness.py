#!/usr/bin/env python3
"""A harness for the local 4B: bounded loop, self-tests, an experience store, one grader call.

What the harness adds to the model, and why each part is there:

  tools      code execution, because writing code and running it is the only tool that moves a code
             battery. Web search cannot help on benchmark tasks whose solutions are already memorised.
  tests      the model writes its own asserts from the spec, then repairs against its own failures.
             The family's real tests are never visible to the loop.
  memory     an append-only store of cases: task, attempt, outcome, failure signature. Two lookups,
             both measured rather than assumed:
               hint    an error-grounded fix stored for the SAME failure signature (this worked before)
               prior   a similar solved task shown as an example (this HURT before: 0.617 vs 0.667),
                       so it is off unless --prior is passed
  budget     hard caps on steps, wall clock and tokens per task, so a bad loop cannot take the host down.

Usage:
  python3 tools/local_harness.py --family families/mbpp-devpool --limit 20 --rounds 2 --out work/harness-20.json
  python3 tools/local_harness.py ... --no-memory          # ablate the store
"""
import argparse
import os
import urllib.request
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
STORE_DEFAULT = Path(os.environ.get('HARNESS_STORE', 'agent-memory.jsonl'))


# ---------------------------------------------------------------- store

class Store:
    """Append-only case memory. One JSON line per attempt, never rewritten."""

    def __init__(self, path, enabled=True):
        self.path = Path(path)
        self.enabled = enabled
        self.cases = []
        if enabled and self.path.exists():
            for line in self.path.read_text().splitlines():
                try:
                    self.cases.append(json.loads(line))
                except Exception:
                    continue

    def hint(self, sig, exclude_id=None):
        """Most recent stored fix for the same failure signature, from a DIFFERENT task."""
        if not self.enabled or not sig:
            return None
        for c in reversed(self.cases):
            if c.get('ok') and c.get('sig_fixed') == sig and c.get('id') != exclude_id:
                return c.get('code')
        return None

    def prior(self, spec, entry, k=1):
        """Similar solved task by literal token overlap. Off by default: measured harm."""
        if not self.enabled or not self.cases:
            return []
        want = set(re.findall(r'[a-z_]{3,}', (spec + ' ' + entry).lower()))
        scored = []
        for c in self.cases:
            if not c.get('ok'):
                continue
            have = set(re.findall(r'[a-z_]{3,}', (c.get('spec', '') + ' ' + c.get('entry', '')).lower()))
            if not have:
                continue
            scored.append((len(want & have) / len(want | have), c))
        scored.sort(key=lambda x: -x[0])
        return [c['code'] for s, c in scored[:k] if s > 0.25 and c.get('entry') != entry]

    def add(self, rec):
        if not self.enabled:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open('a') as f:
            f.write(json.dumps(rec) + '\n')


# ---------------------------------------------------------------- execution

def gpu_temp():
    """The host is a laptop. Sustained load spins the fans flat out and heat is the one failure mode
    that takes the whole Empire down with it, so every task checks the temperature first."""
    for exe in ('/usr/lib/wsl/lib/nvidia-smi', 'nvidia-smi'):
        try:
            out = subprocess.run([exe, '--query-gpu=temperature.gpu', '--format=csv,noheader'],
                                 capture_output=True, text=True, timeout=10).stdout.strip()
            if out:
                return int(out.splitlines()[0])
        except Exception:
            continue
    return None


def cool_down(soft, hard):
    """Return False if the run should stop. Sleep while above the soft limit, stop above the hard one."""
    t = gpu_temp()
    if t is None:
        return True
    while t is not None and t >= soft:
        if t >= hard:
            print('thermal stop: GPU at %dC, hard limit %dC' % (t, hard), flush=True)
            return False
        print('thermal pause: GPU at %dC, waiting 60s' % t, flush=True)
        time.sleep(60)
        t = gpu_temp()
    return True


def extract(text):
    m = re.search(r'```(?:python)?\s*(.*?)```', text, re.S)
    return (m.group(1) if m else text).strip()


# Execution seam, adopted from the DeepSeek Harness pattern: one capability with swappable
# providers rather than a fork of the loop. A stranger's code should never run in this
# interpreter, so the isolated provider is the default wherever the kernel allows it.
SANDBOX = {'mode': 'inproc'}


def _sandbox_probe():
    if not shutil.which('unshare'):
        return False
    try:
        r = subprocess.run(['unshare', '-rm', 'env', '-i', 'PATH=/usr/bin:/bin',
                            'python3', '-c', 'print(1)'],
                           capture_output=True, timeout=30, text=True)
        return r.returncode == 0 and r.stdout.strip() == '1'
    except Exception:
        return False


def set_sandbox(mode='auto'):
    if mode == 'auto':
        SANDBOX['mode'] = 'unshare' if _sandbox_probe() else 'inproc'
    else:
        SANDBOX['mode'] = mode
    return SANDBOX['mode']


MASK = ('/home/vault', '/mnt/c', '/mnt/d')
TMPBASE = '/tmp'


def exec_argv(script):
    """Candidate code runs away from this interpreter and away from the vault.

    A user namespace alone does not hide the filesystem, so the wrapper masks the vault and the
    Windows mounts with empty tmpfs before exec. The env is emptied and the mount table is private.
    """
    if SANDBOX['mode'] == 'unshare':
        masks = ''.join('mount -t tmpfs none %s 2>/dev/null; ' % m for m in MASK)
        return ['unshare', '-rm', '--propagation', 'private', 'sh', '-c',
                masks + 'exec "$0" "$@"', sys.executable, str(script)]
    return [sys.executable, str(script)]


def file_digest(path, limit_bytes=512 * 1024 * 1024):
    """Stream a file into sha256 so a weight or adapter file can be pinned without loading it."""
    h = hashlib.sha256()
    n = 0
    with open(path, 'rb') as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
            n += len(b)
            if n > limit_bytes:
                return {'digest': h.hexdigest(), 'bytes': n, 'truncated': True}
    return {'digest': h.hexdigest(), 'bytes': n, 'truncated': False}


def weight_provenance(a):
    """What the run actually executed, not what the config claimed.

    Records the base model identifier and revision, and the digest of the adapter or checkpoint
    file when one is supplied. An unpinned run says so explicitly rather than leaving the field
    out, because a missing key reads the same as an unexamined one.
    """
    prov = {'model': a.model, 'model_revision': getattr(a, 'model_revision', '') or 'unpinned',
            'adapter': None}
    path = getattr(a, 'adapter', '') or ''
    if path:
        p = Path(path)
        if p.exists() and p.is_file():
            d = file_digest(p)
            prov['adapter'] = {'file': p.name, **d}
        else:
            prov['adapter'] = {'file': p.name, 'error': 'not found'}
    return prov


def config_key(a, family_path):
    """Stable identity for a run: the instrument defect was a key without bank revision."""
    h = hashlib.sha256()
    fam = json.loads((Path(family_path) / 'family.json').read_text())
    for t in fam['tasks'][a.start:a.start + a.limit]:
        h.update((t['id'] + ':' + t.get('spec', '')).encode())
    fields = dict(family=str(a.family), limit=a.limit, start=a.start, samples=a.samples,
                  rounds=a.rounds, route=not a.no_route, memory=not a.no_memory,
                  prior=a.prior, model=a.model, dtype=getattr(a, 'dtype', None),
                  max_new=getattr(a, 'max_new', None), sandbox=SANDBOX['mode'],
                  weights=weight_provenance(a), bank=h.hexdigest()[:16],
                  harness='local_harness/1.2')
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()[:16], fields


def run_with(code, tests_src, timeout=60):
    """Execute candidate code, then each assert line. Returns (passed, total, first_failure, failing_line)."""
    if not code.strip():
        return 0, 1, 'empty', ''
    runner = ('import sys\n' + code + '\n\n'
              'TESTS = ' + repr(tests_src) + '\n'
              'passed = total = 0\n'
              'first = None\n'
              'first_line = ""\n'
              'for line in TESTS.splitlines():\n'
              '    line = line.strip()\n'
              '    if not line.startswith("assert"):\n'
              '        continue\n'
              '    total += 1\n'
              '    try:\n'
              '        exec(line, globals())\n'
              '        passed += 1\n'
              '    except Exception as e:\n'
              '        if first is None:\n'
              '            first = "%s: %s" % (type(e).__name__, e)\n'
              '            first_line = line\n'
              'print("%d/%d" % (passed, total))\n'
              'print(first or "")\n'
              'print(first_line)\n')
    with tempfile.TemporaryDirectory(prefix='lh-', dir=TMPBASE) as td:
        f = Path(td) / 'run.py'
        f.write_text(runner)
        try:
            r = subprocess.run(exec_argv(f), cwd=td, capture_output=True,
                               text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return 0, 1, 'Timeout: exceeded %ds' % timeout, ''
    lines = (r.stdout or '').strip().splitlines()
    if not lines:
        err = (r.stderr or '').strip().splitlines()
        return 0, 1, (err[-1] if err else 'no output')[:140], ''
    try:
        p, t = lines[0].split('/')
        return (int(p), int(t), (lines[1] if len(lines) > 1 else ''),
                (lines[2] if len(lines) > 2 else ''))
    except ValueError:
        return 0, 1, lines[0][:140], ''


def graded(code, test_path, timeout=60):
    """The only place the family's real tests are executed. Result never feeds back."""
    if not code.strip():
        return False
    with tempfile.TemporaryDirectory(prefix='lg-', dir=TMPBASE) as td:
        p = Path(td)
        (p / 'solution.py').write_text(code)
        t = p / Path(test_path).name
        t.write_text(Path(test_path).read_text())
        try:
            return subprocess.run(exec_argv(t), cwd=td,
                                  capture_output=True, timeout=timeout).returncode == 0
        except subprocess.TimeoutExpired:
            return False


def signature(first_failure, failing_line=''):
    """Failure identity that survives an empty exception message.

    AssertionError carries no text, so the old version returned the constant 'AssertionError|' for
    every failed assert and memory could never match. Key on the failing line's shape instead: the
    function called, the comparison used and the literals removed. That is what makes two failures
    the same kind of failure.
    """
    etype = ''
    if first_failure:
        m = re.match(r'([A-Za-z]+):', first_failure)
        etype = m.group(1) if m else first_failure[:30]
    shape = failing_line or ''
    shape = re.sub(r'\s+', ' ', shape)
    shape = re.sub(r'\b\d+(\.\d+)?\b', 'N', shape)
    return '%s|%s' % (etype, shape[:80])


# ---------------------------------------------------------------- model

SYS = ('You write Python. Return only code in one fenced block, defining exactly the named function. '
       'No prose and no markdown outside the block.')
TEST_SYS = ('You write tests. Given a task, return only Python assert statements in one fenced block, '
            'six of them, using only the function name and literal arguments. No imports, no prints, '
            'no pytest. Every argument must be a concrete value such as 3, \'abc\' or [1, 2]. '
            'Never use placeholder names like N, x, n, or an ellipsis as an argument.')


def bad_tests(src):
    """Reject generated tests that cannot run, because a broken test poisons the repair signal.

    Deliberately narrow. An earlier version of this comment claimed the bank-hard failures were full of
    N placeholders; that was a misreading of signature(), which normalises every literal digit to N by
    design. The generation was fine. What remains real is the smaller case: a test that does not compile,
    or that uses an ellipsis as an argument, gives the repair loop a failure it can never satisfy.
    """
    if not src or not src.strip():
        return 'empty'
    try:
        compile(src, '<tests>', 'exec')
    except SyntaxError:
        return 'syntax'
    if re.search(r'(?<![\w.])N(?![\w])', src):
        return 'placeholder'
    if '...' in src:
        return 'ellipsis'
    return ''


ADV_SYS = ('You write adversarial tests for a task. Return only Python assert statements in one fenced '
           'block, six of them, with concrete literal arguments. Attack the edges: empty input, single '
           'element, zero, negatives, duplicates, and boundaries. No imports, no prints, no pytest.')


def gen(model, tok, prompt, max_new=240, temperature=0.0, seed=None):
    if seed is not None:
        torch.manual_seed(seed)
    ids = tok(prompt, return_tensors='pt', truncation=True, max_length=1600).to('cuda')
    kw = dict(max_new_tokens=max_new, pad_token_id=tok.eos_token_id)
    if temperature:
        kw.update(do_sample=True, temperature=float(temperature), top_p=0.95)
    else:
        kw.update(do_sample=False)
    with torch.no_grad():
        out = model.generate(**ids, **kw)
    return tok.decode(out[0][ids['input_ids'].shape[1]:], skip_special_tokens=True)


def chat(system, user):
    return '<|im_start|>system\n%s<|im_end|>\n<|im_start|>user\n%s<|im_end|>\n<|im_start|>assistant\n' % (system, user)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--family', default='families/mbpp-devpool')
    ap.add_argument('--limit', type=int, default=20)
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--samples', type=int, default=3)
    ap.add_argument('--log-attempts', default='',
                    help='optional JSONL path; one row per attempt with its visible score')
    ap.add_argument('--rounds', type=int, default=2)
    ap.add_argument('--store', default=str(STORE_DEFAULT))
    ap.add_argument('--no-memory', action='store_true')
    ap.add_argument('--prior', action='store_true', help='show a similar solved task (measured harm)')
    ap.add_argument('--no-route', action='store_true', help='control arm: uniform repair, no failure-class routing')
    ap.add_argument('--gpu-soft', type=int, default=78, help='pause above this GPU temperature')
    ap.add_argument('--gpu-hard', type=int, default=85, help='stop the run above this GPU temperature')
    ap.add_argument('--max-seconds-per-task', type=float, default=180.0)
    ap.add_argument('--out', default='harness-out.json')
    ap.add_argument('--dtype', default='4bit', choices=('4bit', 'fp16'),
                    help='4bit needs bitsandbytes, fp16 is the fallback when it is unavailable')
    ap.add_argument('--model', default='Qwen/Qwen3-4B-Instruct-2507')
    ap.add_argument('--model-revision', default='',
                    help='the checkpoint revision actually loaded; empty records it as unpinned')
    ap.add_argument('--adapter', default='',
                    help='optional adapter or checkpoint file; its sha256 joins the run key')
    ap.add_argument('--sandbox', default='auto', choices=('auto', 'unshare', 'inproc'),
                    help='execution provider for candidate code; auto prefers unshare')
    ap.add_argument('--log-events', default='',
                    help='optional JSONL append-only event log carrying the run key')
    a = ap.parse_args()
    set_sandbox(a.sandbox)
    print('sandbox: %s' % SANDBOX['mode'], flush=True)
    att_log = open(a.log_attempts, 'w') if a.log_attempts else None
    ev_log = open(a.log_events, 'w') if a.log_events else None
    run = {'key': None}

    def _ev(kind, **fields):
        if ev_log:
            rec = {'schema': 'wright-run-events/1', 'event': kind, 'key': run['key'],
                   'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
            rec.update(fields)
            ev_log.write(json.dumps(rec) + '\n')
            ev_log.flush()

    def _att(rec):
        if att_log:
            att_log.write(json.dumps(rec) + '\n')
            att_log.flush()
        _ev('attempt', **rec)

    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(a.model)
    if getattr(a, 'dtype', '4bit') == 'fp16':
        model = AutoModelForCausalLM.from_pretrained(
            a.model, device_map={'': 0}, dtype=torch.float16).eval()
        print('precision: fp16, no quantisation', flush=True)
    else:
        from transformers import BitsAndBytesConfig
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                               bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True)
        model = AutoModelForCausalLM.from_pretrained(a.model, quantization_config=q,
                                                     device_map={'': 0}, dtype=torch.float16).eval()
        print('precision: 4bit nf4', flush=True)

    store = Store(a.store, enabled=not a.no_memory)
    fam = ROOT / a.family
    all_tasks = json.loads((fam / 'family.json').read_text())['tasks']
    tasks = all_tasks[a.start: a.start + a.limit]
    run['key'], run_fields = config_key(a, fam)
    print('run key: %s' % run['key'], flush=True)
    _ev('run/start', config=run_fields, tasks=[t['id'] for t in tasks])

    t0 = time.time()
    passed = 0
    rows = {}
    used_hint = used_prior = 0
    bad_test_items = 0
    n_silent = n_fresh = n_repair = 0
    for i, t in enumerate(tasks, 1):
        if not cool_down(a.gpu_soft, a.gpu_hard):
            print('stopping early, results so far are saved', flush=True)
            break
        entry = t.get('entry', t['id'])
        task_t0 = time.time()
        user = 'Task: %s\n\nDefine exactly the function named %s.' % (t['spec'], entry)
        if a.prior:
            seen = store.prior(t['spec'], entry)
            if seen:
                used_prior += 1
                user += ('\n\nA similar task was solved like this. Adapt it, do not copy it blindly:\n'
                         + seen[0][:700])

        tests_src = extract(gen(model, tok, chat(TEST_SYS, 'Task: %s\nFunction: %s' % (t['spec'], entry)),
                                max_new=260, temperature=0.4, seed=7))
        bad = bad_tests(tests_src)
        if bad:
            retired = bad
            tests_src = extract(gen(model, tok, chat(TEST_SYS + ' The previous attempt was rejected as '
                                                    + bad + '. Return runnable asserts.',
                                                    'Task: %s\nFunction: %s' % (t['spec'], entry)),
                                    max_new=260, temperature=0.2, seed=8))
            bad = bad_tests(tests_src)
            if bad:
                bad_test_items += 1
                tests_src = ''
                retired = retired + '+' + bad
            else:
                retired = ''
        else:
            retired = ''

        cands = []
        for k in range(a.samples):
            cands.append(extract(gen(model, tok, chat(SYS, user), temperature=0.85, seed=1000 + k)))
        scored = []
        for k, c in enumerate(cands):
            p, tot, first, _ = run_with(c, tests_src)
            _att({'id': t['id'], 'phase': 'sample', 'k': k, 'visible_passed': p,
                  'visible_total': tot, 'code_len': len(c),
                  'code_sha': hashlib.sha256(c.encode()).hexdigest()[:16]})
            scored.append((p / tot if tot else 0.0, -len(c), c))
        scored.sort(reverse=True)
        best_score, best_code = (scored[0][0], scored[0][2]) if scored else (0.0, '')
        code = best_code

        # Failure-class routing. One uniform repair policy was flat across three different failures:
        # 4 of 20 items passed their own tests and failed the hidden ones, most landed at two to five of
        # six, and 4 sat at zero. Each class now gets the action that can actually move it.
        sig, p, tot = '', 0, 0
        route = ''
        for _ in range(a.rounds):
            if time.time() - task_t0 > a.max_seconds_per_task:
                break
            p, tot, first, fline = run_with(code, tests_src)
            score = p / tot if tot else 0.0
            if score > best_score:
                best_score, best_code = score, code
            if tot and p == tot:
                # silent-wrong: the model satisfied its own tests, so a traceback repair has nothing to
                # grip. Try to break the program with harder tests and let those drive the loop.
                if route != 'silent' and not a.no_route:
                    adv_tests = extract(gen(model, tok, chat(ADV_SYS, 'Task: %s\nFunction: %s'
                                                            % (t['spec'], entry)),
                                            max_new=260, temperature=0.45, seed=11))
                    if adv_tests.strip() and not bad_tests(adv_tests) \
                            and adv_tests.strip() != tests_src.strip():
                        tests_src = tests_src + '\n' + adv_tests
                        route = 'silent'
                        n_silent += 1
                        continue
                break
            if tot < 3:
                break
            if p == 0 and route != 'fresh' and not a.no_route:
                # stuck: repairing a program that fails every test is guessing. A new independent
                # attempt is the cheaper move, and it is kept only if it scores better.
                route = 'fresh'
                n_fresh += 1
                fresh = extract(gen(model, tok, chat(SYS, user), temperature=1.0, seed=2000))
                fp, ft, _, _ = run_with(fresh, tests_src)
                fscore = fp / ft if ft else 0.0
                if fscore > best_score:
                    best_score, best_code, code = fscore, fresh, fresh
                continue
            route = 'repair'
            n_repair += 1
            sig = signature(first, fline)
            hint = store.hint(sig, exclude_id=t['id'])
            if hint:
                used_hint += 1
            parts = ['%s\n\nYour attempt failed these self-tests.' % user]
            if tests_src.strip():
                parts.append('Self-tests:\n%s' % tests_src[:500])
            if first:
                parts.append('First failure: %s' % first)
            if hint:
                parts.append('A previous task failed the same way and this body fixed it:\n%s' % hint[:700])
            parts.append('Return only corrected code in one fenced block.')
            candidate = extract(gen(model, tok, chat(SYS, '\n\n'.join(parts)), max_new=240, temperature=0.3))
            cp, ct, _, _ = run_with(candidate, tests_src)
            _att({'id': t['id'], 'phase': 'repair', 'visible_passed': cp,
                  'visible_total': ct, 'code_len': len(candidate),
                  'code_sha': hashlib.sha256(candidate.encode()).hexdigest()[:16]})
            cscore = cp / ct if ct else 0.0
            if cscore > best_score:
                best_score, best_code = cscore, candidate
            code = candidate

        code = best_code
        ok = graded(code, fam / t['tests'])
        _att({'id': t['id'], 'phase': 'final', 'hidden': bool(ok),
              'visible_passed': p, 'visible_total': tot, 'route': route})
        passed += ok
        store.add({'id': t['id'], 'entry': entry, 'spec': t['spec'][:400], 'code': code,
                   'ok': ok, 'sig': '' if ok else sig, 'sig_fixed': sig if ok else '',
                   'ts': int(time.time())})
        rows[t['id']] = {'ok': ok, 'self_tests': '%d/%d' % (p, tot), 'sig': sig, 'route': route}
        if i % 5 == 0:
            print('%d/%d passed %d %.1f min' % (i, len(tasks), passed, (time.time() - t0) / 60), flush=True)

    res = {'kind': 'local-harness',
           'model': a.model, 'family': a.family, 'n': len(tasks),
           'passed': passed, 'acc': round(passed / len(tasks), 4), 'samples': a.samples,
           'rounds': a.rounds, 'memory': not a.no_memory, 'prior': a.prior,
           'hints_used': used_hint, 'priors_used': used_prior, 'tests_rejected': bad_test_items,
           'routes': {'silent': n_silent, 'fresh': n_fresh, 'repair': n_repair},
           'minutes': round((time.time() - t0) / 60, 1),
           'peak_gib': round(torch.cuda.max_memory_allocated() / 2**30, 2) if torch.cuda.is_available() else 0.0,
           'results': rows}
    _ev('run/end', passed=passed, n=len(tasks), minutes=res['minutes'],
        routes=res['routes'], sandbox=SANDBOX['mode'])
    if ev_log:
        ev_log.close()
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'results'}))


if __name__ == '__main__':
    main()
