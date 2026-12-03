# Wright: artefacts for the technical report

Supporting material for **Nulls on a laptop: harness interventions on a 4B code model, a denominator audit and one mechanism that works** (Technical Report EL-TR-2026-12-01, Security Division, Empire Labs Pty Ltd).

## Where to read it

- Report in this repository: [`REPORT.md`](REPORT.md)
- Kaggle dataset, bank and artefacts: https://www.kaggle.com/datasets/narko4u/wright-hard-bank
- Kaggle walkthrough, which re-runs the gradability check: https://www.kaggle.com/code/narko4u/wright-hard-bank-walkthrough

## Contents

- `REPORT.md`: the report.
- `harness/`: the evaluation loop. `local_harness.py` runs the model, executes the visible tests and repairs on failure. `fix_bank_names.py` is the gradability lint. `harness_search.py` is the fixed-budget candidate runner. `bank_gate.py` and `bank_power.py` are the acceptance and power tools.
- `bank/bank-hard/`: the 110-item hard band, with one test file per item and `family.json` holding prompts and signatures.
- `runs/`: the JSON artefact behind every number in the report.

## Reproducing the headline checks

Gradeability of the bank, which should report zero unsolvable items:

```
python3 harness/fix_bank_names.py --check --family bank/bank-hard
```

A scored run on the hard band, three samples per item, selection by test execution:

```
python3 harness/local_harness.py --family bank/bank-hard --limit 110 --samples 3 \
    --rounds 1 --no-memory --out runs/local-110.json
```

The k=8 selection result in the report is computed from the eight attempts recorded in `runs/p017-paired.json` rather than from a separate run. Selecting on visible-test execution over those attempts reproduces it.

## What is not here

The evidence ledger and the working journal are internal and are not released. They contain assessments that are not part of the measurement.

## Provenance and licence

The prompts derive from MBPP (Austin et al., arXiv:2108.07732), released by Google Research under Apache 2.0. Test files have been rewritten or repaired and eleven items in this band were corrected after an ungradability defect described in the report. The harness is original work.

Code is released under Apache 2.0. The bank and run artefacts are released under CC BY 4.0 with the attribution above. See `LICENSE` and `NOTICE`.

## Citation

```
Security Division, Empire Labs Pty Ltd. Nulls on a laptop: harness interventions on a 4B code model,
a denominator audit and one mechanism that works. Technical Report EL-TR-2026-12-01, December 2026.
```

Recovered per-item records, pinned at this commit rather than at a moving branch: [P-017 first-success indices](https://github.com/narko4u/wright-harness/tree/597dcb0/runs).

## Execution provider

`harness/local_harness.py` runs candidate code through a swappable provider, chosen with `--sandbox`.
`auto`, the default, prefers `unshare`: a user namespace with a private mount table that masks
`/home/vault`, `/mnt/c` and `/mnt/d` with empty tmpfs and empties the environment before the candidate
starts. `inproc` reproduces the historical behaviour and exists only so old numbers can be explained.

Verified by `harness/test_seams.py`, which proves a passing candidate scores, a failing one does not,
the environment carries no credentials, the vault is not listable from inside, a timeout stays a
timeout, and the run key changes when the item set changes.
