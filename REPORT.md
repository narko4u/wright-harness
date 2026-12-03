# Harness comparisons on a hosted 4B model

**Twelve paired comparisons across code-task bands, a denominator audit and one oracle ceiling**

Security Division, Empire Labs Pty Ltd

Technical Report EL-TR-2026-12-01 · 2 December 2026

---

## Abstract

Small language models are now cheap enough to run on a laptop and harness engineering is widely claimed to recover much of the gap to larger models. We test that claim under a fixed budget on a hard algorithmic code bank of 110 items, using a 4B instruction model at 4-bit precision measured on a hosted 16GB GPU. Peak memory is 2.6GiB, so the same weights would fit a 4GB laptop GPU, a potential laptop deployment target that was not tested here; no measurement in this report was taken on that hardware. We report twelve recorded comparisons across eight mechanisms, plus four post-repair intervention comparisons and one repaired-bank baseline. One result is confirmed and it is inference scaling rather than a harness policy: count an item correct if any of several sampled attempts passes its tests. On the easy band with a hosted API model, best-of-three added 8.0 and 10.5 points across two 200-item replications (p 0.0025 and p 0.0001). On the hard band with the 4B, counting an item correct if any of eight attempts passed its hidden tests moved the score from 13 to 22 of the 99 gradable items, an increase of 9.09 points (exact two-sided McNemar p 0.0039). That number is an oracle ceiling: the eight attempts were graded against the hidden tests, not filtered by a selector that could be deployed. The distance between the ceiling and a real selector is left open here and the one measurement we can make is unpromising: among finished programs on the repaired control, passing every self-test predicted a hidden pass 3 times in 22, which is indistinguishable from the 0.155 base rate (Fisher exact p 1.00). We attribute both to purchased compute rather than to a smarter policy. No other comparison established its claimed improvement under its stated criteria and several of those nulls remain confounded or incomplete rather than clean negatives: supervised fine-tuning on 566 records, a 2.25x parameter increase to a 9B model, a memory store, procedure search, failure-class routing tested twice and a stricter test-writing prompt. We also report a denominator defect found during the work: eleven of the 110 hard items were ungradable by construction because their assertions named a function other than the one under test. On the twenty-item development slice the defect hid more than half of the measured capability, taking the score from 3 to 7 of 20 once repaired. On the full bank it cost one item and the repaired baseline measured end to end is 17 of 110 at three samples or 0.1545. We publish the detection lint, the repaired bank, the harness and the run artefacts and we restate every affected number.

## Findings

- **One effect is confirmed and it is not a policy.** Counting an item correct when any attempt passes it is the only comparison with a confirmed effect and it is confirmed on two different substrates, with one caveat that changes its meaning on the hard band: those attempts were graded against hidden tests, so that arm is an oracle ceiling rather than a selector that can be deployed.
- **Weights, fine-tuning, memory, procedures, routing and prompt tightening did not establish an improvement.** Twelve comparisons, eight mechanisms, one repeated result. Several of those nulls are confounded or incomplete and none of them is a clean proof of absence.
- **A tenth of the bank was ungradable.** Eleven of 110 items could not be passed under the submission contract used here, because their assertions named a function other than the one under test (section 2.1). On the twenty-item development slice the same defect took the measured baseline from 3 to 7 of 20 once repaired, which changed how every earlier comparison on that slice read.
- **The defect changed the full-bank count by one item and the slice count by four.** The repaired 110-item control scores 17 of 110 at three samples. The damaged figure was 16. On the slice the repaired score is 7 of 20 against 3 of 20, four items. The full-bank arithmetic does not reconcile item by item: seven of the eleven now pass in the repaired control, which is more than the net change of one, so offsetting losses exist elsewhere in the bank and cannot be separated with the records we hold. That is stated here rather than smoothed over.
- **110 items cannot resolve small effects.** For the comparisons with the discordance observed here, the paired interval on the delta runs from roughly minus 9 to plus 7 points, so a three-point harness effect would be invisible. That interval belongs to those comparisons and is not a licence to read every null as excluding all larger effects; each comparison is bounded by its own interval.
- **Visible tests were a poor selector here.** Of 22 programs that passed every self-test, 3 passed the hidden tests, a precision below the 0.155 base rate. The harness's own repair loop selects on exactly that signal.
- **Nulls are the deliverable as much as the gain.** Each one excludes effects larger than its own reported interval, for that comparison only and stops that route being retried blindly by us or by anyone reading. At this sample size a null is not proof of absence.

## Corrections in this revision

This is revision 7 of the report. The corrections below were introduced at revision 2 after an adversarial review of the published artefact found errors that change reading rather than wording and they are carried forward unchanged. Revisions 3 to 7 are identified at the end of this section.

1. **Substrate.** Revision 1 described the 4B arms as run on a single consumer GPU with 4GB of memory. The run record for the hard-band arms, `agent-transition-battery/runs/p017-paired.json` with a copy in `runs/`, records `env.gpus` as two `Tesla T4` units of 14.6GiB and the repaired 110-item control ran as a hosted kernel with GPU enabled. Peak use of 2.6GiB is a footprint measurement, not evidence about the device that produced the numbers. Every 4B number in this report was measured on a hosted 16GB part.
2. **Statistic convention.** Revision 1 printed p 0.00195 and called it exact McNemar. For nine discordant pairs all in one direction, the two-sided exact value is 2/512 = 0.0039 and 0.00195 is the one-sided value. The report now prints the two-sided value and names the convention.
3. **Oracle versus selector.** Revision 1 said eight attempts were filtered by the visible tests. In the arm that produced the count, each attempt was graded against the item's hidden tests and the item was marked solved at the first attempt that passed. That is pass@8 as an oracle ceiling. No selector that must choose on visible evidence alone was measured, so no claim about a deployable selection policy is supported by this data.
4. **Arithmetic in the Findings.** Revision 1 said the bank defect cost five items on the development slice. The slice moves from 3 to 7 of 20, which is four items. Five was the number of defective items present in the slice.
5. **Scope of a null.** Revision 1 said each null closes a route. Section 8 says a null at this sample size only rules out effects larger than the interval. The Findings now match Section 8.

Revision 10 adds section 5.2, the preregistered P-021 selector test: 110 items, eight samples each, the pool frozen before grading. The selector lost 1 of 110 against an oracle, which is below the preregistered five-item bar, so the decision rule closes the verifier lane and moves the next cycle to generation and test authoring. The run recorded its weights as unpinned, which is disclosed in place. Revision 9 narrows two sentences that overstated an absence: the flat association in section 5.1 is now reported as no association detected by the stated analysis in this sample, with a note that p 1.00 does not establish that no information exists. Revision 8 corrects three defects that survived every earlier pass, all found by an internal red team rather than by the reviewer. Section 5.1 is rebuilt from the per-item file: final visible score shows no detectable association with the hidden outcome, exact Fisher p 1.00, the point estimate of 0.136 was previously described as below the base rate which overstated it and the table now shows the non-monotone shape. The item-level instability is disclosed: the repaired control and the pre-repair base run share only 10 of their solved items. The claim that the model solves almost none of the eleven ungradable items is withdrawn: seven of them pass in the repaired control, so the full-bank arithmetic does not reconcile item by item and is stated as unresolved. All citations of `runs/p017-paired.json` now resolve, because the file is copied into the repository that cites it. Revision 7 applies the thirteen named consistency corrections from the review of 2 December: revision label, subtitle scope, the laptop claim, the impossibility and intervention wording, the blanket zero-change and interval claims, the selector and causation wording in section 5.1, the signal contradiction between sections 5 and 5.1, the stale retrieval and pin statements and the digest labels. No number changed in this revision. Revision 6 adds the recovered P-017 first-success-index records to the record, names revision 5 as superseded and labels the files precisely; no training or inference was performed to produce them. Revision 5 pins the P-017 adapter, which was previously listed as missing evidence: the weights were still in the kernel output, are now retrieved, hashed into `runs/p017-adapter-manifest.json` and stored privately. Revision 4 adds the per-item repaired-control artefact and the visible-versus-hidden analysis in section 5.1. Two further defects are code defects in the published harness and are disclosed rather than repaired in this revision. The adversarial-test route appends tests without rescoring the incumbent, so an incumbent at a perfect visible score cannot be displaced on the enlarged test set; historical routing nulls are therefore confounded and are not evidence of causation. And the harness executes generated code in a temporary directory with a shared interpreter and inherited environment, which is not an isolation boundary; results should be reproduced behind an external sandbox before any deployment claim.


## 1. The setting

The subject is a 4B instruction model, `Qwen/Qwen3-4B-Instruct-2507`, quantised to 4-bit. Every 4B measurement in this report was taken on a hosted 16GB GPU part, where peak memory during a scored run is 2.6GiB. The same weights could fit a 4GB laptop GPU as a potential deployment target, but no number here was measured on one. The 2.6GiB footprint makes a 4GB laptop GPU plausible as a deployment target. That is a hypothesis, not a tested result: no measurement here was taken on that hardware, the adapter and tokenizer files are pinned by a published manifest with full digests (Appendix B), while the base model revision and runtime stack remain partly unpinned and reproduction on a laptop remains unverified.

The harness wraps that model in a loop. It writes a function, runs the visible tests and repairs on failure. Attempts, samples and rounds are configuration rather than code. The harness is the object of study and the weights are held fixed throughout except where a comparison explicitly changes them.

Not every comparison was run on the 4B. The early easy-band work used a hosted API model and the table records the substrate for each row rather than pooling them. Mixing substrates inside one number would be the kind of error this report exists to criticise.

## 2. The bank

The bank contains 644 items: 529 easy, 110 hard and 5 of intermediate difficulty. The hard band is the measurement surface for every claim about the 4B model, because the easy band saturates and because easy-band improvement has repeatedly failed to transfer.

### 2.1 The defect

Eleven of the 110 hard items were ungradable by construction. Their assertions called a function other than the one the submission was required to define. A correct solution could never pass through the submission contract as written; the tests failed with `NameError` before any assertion could run. The items were mbpp_6, 18, 56, 70, 164, 580, 592, 630, 735, 751 and 797.

The consequence is arithmetic, not opinion and it differs by sample. The twenty-item development slice contained five of the eleven, so its maximum achievable score was 15 of 20. Our baseline measured 3 of 20 and was read as 0.15. After repair the same model at the same settings measured 7 of 20 or 0.35. On that slice the defect had hidden more than half of the model's measured capability.

On the full hard band the effect is much smaller, although not for the reason an earlier revision gave: seven of the eleven are solved by the repaired control, which is more than the net one-item change and leaves the item-level accounting unresolved as noted in section 2.2. Three-sample pass@3 was 16 of 110 before the repair and 17 of 110 after it, a difference of one item. The end-to-end repaired control is 17 of 110 or 0.1545, over 116.7 minutes at a peak of 2.62GiB.

Both numbers matter. The slice tells you how badly a small sample can be misread. The full bank tells you how little the same defect moves a large one.

### 2.2 The repair and the lint

Assertions were rewritten to call the graded entry point and a lint was added: `harness/fix_bank_names.py --check`. The detector collects every call on each assertion line, removes a fixed set of helper names such as `isclose`, `sorted` and `len` and tests whether the entry point appears among the remainder. Presence, not position, because the function under test may appear anywhere on the line. The lint currently reports zero detected entry-name mismatches and exits non-zero if that changes. It checks presence of the entry name, not semantic solvability; reference-solution positives and wrong-solution negatives are still required before it can be called a gradability gate.

Two earlier versions of the lint were wrong, reporting six and then one false positive, because they treated the first call or any call as the subject. We report the false starts because the same mistake is available to anyone reimplementing it.

## 3. Protocol

Each intervention is preregistered with its decision rule before the run and each is followed by a decision note that records the result whether or not it was wanted. Comparisons are paired on identical items. Significance is exact McNemar on discordant pairs, which is the correct test for a paired binary outcome at this sample size and needs no approximation.

One variable moves at a time. A harness change and a substrate change are never combined in a single run, because a combined run cannot attribute its effect. Runs record wall clock, peak memory and token counts alongside accuracy.

Every number in this report traces to a committed run artefact listed in Appendix B. The number that does not is labelled as such.

## 4. Results

Twelve recorded comparisons across eight mechanisms. Substrate is the model each arm ran on: `4B` is the 4B model measured on a hosted 16GB GPU, `API` is the hosted model used for early easy-band work, `0.5B` and `1.5B` are smaller local coder models, `9B` is the larger local model in section 4.2. Band is the evaluation set, n the number of paired items and p the exact two-sided McNemar value where one is defined.

Rows marked before repair were scored against the bank that still contained the eleven ungradable items. Their rates are quoted as measured. Section 5 restates the two that matter on the 99 gradable items.

| Id | Mechanism | Substrate | Band | n | Base | Treated | Delta | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| B-1 | Best-of-three | API | mbpp | 200 | 0.655 | 0.735 | +8.00 | 0.0025 | confirmed |
| B-2 | Best-of-three, replication | API | mbpp | 200 | 0.655 | 0.760 | +10.50 | 0.0001 | confirmed |
| B-3 | Best-of-three | API | mbpp | 120 | 0.692 | 0.750 | +5.83 | 0.0923 | null |
| B-4 | Best-of-three | API | mbpp | 60 | 0.717 | 0.817 | +10.00 | 0.0313 | confirmed, small n |
| P-013 | Execution-gated sampling | 4B | hard | 110 | 0.1182 | 0.1727 | +5.45 | 0.0312 | screen only |
| P-017 | SFT on 566 easy traces, before repair | 4B | hard | 110 | 0.1182 | 0.1182 | 0.00 | 1.0 | null |
| W-05 | Smaller weights, combined | 0.5B | mbpp | 100 | not recorded | not recorded | +3.33 | 0.5572 | null |
| P-003 | Smaller weights | 1.5B | mbpp hold | 60 | not recorded | not recorded | +3.33 | 0.7266 | null |
| P-004 | Procedure search | API | mbpp test | 60 | not recorded | not recorded | +3.33 | 0.7266 | null |
| P-004R | Procedure search, rerun | API | mbpp hold | 60 | not recorded | not recorded | -8.33 | 0.0625 | null |
| P-009 | Memory store against none | 4B | devpool | 20 | 0.850 | 0.850 | 0.00 | not recorded | null |
| P-006 | Agent loop against one-shot | 4B | devpool | 20 | 0.550 | 0.700 | +15.00 | 0.2500 | pilot, unconfirmed |

### 4.2 After the repair

Four intervention comparisons were run after the bank repair, plus one repaired-bank baseline. They are reported separately because they sit on the corrected denominator and the baseline is not an intervention.

| Route | Substrate | Band | n | Control | Treated | Delta | p | Verdict |
|---|---|---|---|---|---|---|---|---|
| Repaired-bank control, three samples | 4B | hard, repaired | 110 | not applicable | 17 of 110 | 0.1545 | not applicable | baseline |
| Failure-class routing | 4B | hard, repaired | 20 | 3 of 20 | 3 of 20 | 0.00 | 1.0 | null |
| Failure-class routing v2 | 4B | hard, repaired | 20 | 7 of 20 | 6 of 20 | minus 1 item | 0.5 | null |
| Stricter test-writing prompt | 4B | hard, repaired | 20 | 3 of 20 | 3 of 20 | 0.00 | 1.0 | null |
| 9B substrate, pass@8 | 9B | hard | 110 | 22 of 110 | 20 of 110 | minus 1.82 | 0.8145 | null |

## 5. The one confirmed effect and what it is not

The only confirmed effect in this record comes from drawing more attempts. On the hosted API band the selection was made by executing visible tests. On the hard band with the 4B the count is different in kind: the attempts were graded against hidden tests, so it measures coverage that a selector could in principle reach, not the accuracy of a selector that exists. That distinction matters because improving the model's distribution and improving the selection over a distribution it already has are routinely conflated.

The k=8 result is 13 of 110 at one greedy attempt rising to 22 of 110 when an item counts as solved if any of eight attempts passes the hidden tests. The eight attempts were graded against the hidden tests in the run that produced them, so this is pass@8 as an oracle over hidden tests, not the harness's visible-test filter and not a selector whose accuracy has been measured. Eleven of those 110 items could never be passed by either arm, so they contribute nothing but noise to both rates. On the 99 gradable items the same counts read 13 of 99 or 0.1313, against 22 of 99 or 0.2222: a gain of 9.09 points at exact two-sided McNemar p 0.0039, one-sided 0.00195. Removing the impossible items raises both rates and raises the delta and it cannot change the discordant counts, because an item that fails in both arms is neither a gain nor a loss. The p value is therefore identical under either denominator. Pass@3 is 16 of 110 or 16 of 99 on the gradable set.

The arms are nested: the treated arm sees strictly more computation than the control. A fair reading is that eight attempts buy a better chance of at least one pass, which is a compute purchase at a known price, not evidence of a smarter agent.

### 5.1 Association between final self-test scores and hidden outcomes

The repaired control now ships per item: `runs/w110-control-items.json` records, for each of the 110 items, the final program's visible self-test score, the hidden outcome and the route taken. That makes one question answerable without a new run and the answer, stated carefully, is that no association between final visible score and the hidden outcome was detected by this analysis in this sample.

| Visible self-tests passed | Items | Hidden passes | Rate |
| --- | --- | --- | --- |
| 0 of 6 | 32 | 2 | 0.063 |
| 1 of 6 | 4 | 0 | 0.000 |
| 2 of 6 | 11 | 2 | 0.182 |
| 3 of 6 | 8 | 2 | 0.250 |
| 4 of 6 | 10 | 3 | 0.300 |
| 5 of 6 | 22 | 5 | 0.227 |
| 6 of 6 | 22 | 3 | 0.136 |

Every hidden pass rate in the table is compatible with the base rate of 17 of 110. For the 22 items at a perfect visible score against the 88 below it, the exact Fisher test gives p 1.00. The relation is not monotone: the best bucket is 4 of 6, not 6 of 6 and the perfect bucket is the lowest. Reporting `0.136` as a precision below the base rate would overstate what this shows, since the interval spans chance. The correct statement is narrower: no association was detected between passing every visible self-test and passing the hidden tests (exact Fisher p 1.00) and a p of 1.00 does not by itself establish that no information exists. In the other direction, 14 of the 17 hidden passes never reached a perfect visible score.

Three limits apply and each is a correction to an earlier revision. These are final programs only: `w110-control-items.json` has four fields per item and records no discarded candidates, no per-attempt visible scores and no program text, so this measures calibration of final outputs, not the accuracy of a selector. The run is one sample of a noisy quantity: the repaired control's 17 items and the pre-repair base run's 22 items share only 10 items, so the union of solved items is 29 and any single-run count understates what the model can reach. And a visible-test policy was never actually run as a selector, so the hard-band figure stays labelled oracle coverage rather than selector accuracy.

The repaired control changes the baseline without touching the mechanism. At three samples on the repaired bank the model scores 17 of 110. At eight attempts on the pre-repair bank it scored 22 of 110. Those are not the same experiment and the report does not present them as a sequence. What they establish together is narrower and still useful: oracle coverage scales with the number of attempts, the realised selection accuracy of a visible-test policy was not measured, the repaired baseline is 0.1545 and a k=8 restatement on the repaired bank remains unmeasured.

Two limits follow. The mechanism saturates: gains depend on some attempt succeeding, so items that are never solved at any k cannot be recovered by more computing. And the selection is only as good as the filter. Our filter is execution of model-written visible tests, which on final repaired programs was a weak predictor of hidden outcomes (section 5.1) and on fresh samples was a strong one (section 5.2); the difference between those two settings is repair and it is untested. The filter is also absent on tasks without tests.

### 5.2 The preregistered selector test

P-021 asked a narrower question than the report has been circling: with eight independent samples per item and the pool frozen before any hidden test runs, how much does the visible-test selector lose against an oracle that may take any of the eight?

The run is `narko4u/wright-p021-fixed-pool`, 110 items, eight samples each at temperature 0.85 with seeds 1000 to 1007, 880 attempts, all 110 items complete and none faulted. The runner is `tools/p021_runner.py`: phase one writes the pool and freezes selection, phase two refuses to grade unless every item has exactly eight attempts and exactly one selected. Artefacts are `runs/p021-pool.jsonl` and `runs/p021-graded.jsonl`.

The preregistered result is a near-total absence of selector loss:

| Quantity | Value | Interval |
| --- | --- | --- |
| Deployed, select best visible | 25 of 110, 0.2273 | 0.159 to 0.314 |
| Oracle, any of eight | 26 of 110, 0.2364 | 0.167 to 0.324 |
| Selector loss | 1 of 110, 0.0091 | 0.002 to 0.050 |

One item was lost, `fold_accents`, where at least one sample passed the hidden tests and the selected sample did not. The preregistered decision rule required a gap of at least five items and an AUC below 0.6 with an interval excluding 0.5. The gap is one item, so the rule fires the other way: **the selector discarded little and the next spend moves to generation and test authoring.** The verifier lane gets no support from this experiment.

The discrimination is not marginal. Treating the visible pass fraction as a score for the hidden outcome, AUC is 0.944 across all 880 attempts and 0.976 across the 110 selected, with a bootstrap interval of 0.921 to 1.000. At k=8 on this bank, the visible tests are a strong predictor, not a weak one.

That directly contradicts section 5.1 and the contradiction is worth stating rather than smoothing. There, 3 of 22 final programs at a perfect visible score passed the hidden tests. Here, 24 of 24 selected samples at a perfect visible score passed. The difference between the two settings is repair: section 5.1 scores the final output of a repair loop, this section scores a fresh sample that was never edited against the tests. The exploratory hypothesis is that repair overfits the visible tests while fresh sampling does not. It is not tested and it is not causal; it is the next question rather than a conclusion.

One further descriptive comparison and it is exploratory because the protocol differs: 25 of 110 at eight fresh samples without repair, against 17 of 110 at three samples with repair. That is plus 7.3 points and it is confounded by both the sample count and the absence of repair. It is not evidence that either change caused the gain.

Three limits apply. The run recorded `model_revision` as `unpinned`, so the exact weights are not pinned even though the model name is. That is a provenance defect in this run, disclosed here rather than repaired after the fact and the harness recorded it correctly instead of pretending otherwise. The result is one model on one bank. And AUC on the visible fraction is a summary of ranking quality, not a measure of what the selector would do on a different test distribution.

The practical consequence is a redirection. The selector was the candidate bottleneck and at k=8 it recovers 25 of the 26 items an oracle could reach. Spending the next cycle on a better verifier would be spending it on a problem this bank does not have. The next cycle tests generation and test authoring instead and P-023's selection component is moot as written.

## 6. What did not work

The nulls are the larger part of the record and the more useful one.

**Weights.** Three substrate comparisons, 0.5B and 1.5B coder models on the easy band and 9B on the hard band, produced deltas of plus 3.33, plus 3.33 and minus 1.82 points, none distinguishable from zero. The 9B comparison is the sharpest: 22 of 110 against 20 of 110 at pass@8 and 0.8145, with a 2.25x parameter increase invisible at this sample size.

**Fine-tuning.** The harvest pool held 544 solved easy tasks. From it, 632 supervised records were written and split into 566 training records covering 388 distinct tasks and 66 evaluation records covering 44 distinct tasks, with zero task overlap between the splits. Two epochs at rank 16 produced an adapter that scored identically to the base model: 13 of 110 both arms, p 1.0, two discordant items each way. Easy-band traces did not transfer to the hard band. Task-level disjointness is established. Family-level exclusion and split manifests are still not established. The adapter itself is now pinned: `runs/p017-adapter-manifest.json` records the sha256 of `adapter_model.safetensors` as d2fb5e717c2c1d0b and of the four companion files and the weights are stored under `adapters/p017` in the private run dataset.

**Memory and procedures.** A memory store moved nothing at 0.85 against 0.85. Procedure search added 3.33 points on one split and lost 8.33 on a rerun, which is what noise looks like when it is measured twice.

**Routing.** Failure-class routing split failures into silent-wrong, zero-scoring and near-miss categories and dispatched a different repair strategy to each. Twice it moved nothing: 3 against 3 on the first bank and 7 against 6 after the repair. The mechanism's principle is plausible, but the historical comparisons are confounded by an incumbent-rescoring defect in the harness: adversarial tests were appended without rescoring the incumbent, so a program at a perfect visible score could not be displaced. The cause of the observed outcomes is unresolved and no causal claim is made.

**Prompt tightening.** Demanding concrete test arguments and banning placeholders produced no measurable change, which was the correct outcome for a prompt that addressed a defect that did not exist. The placeholders we believed we had found were an artefact of our own signature normaliser.

## 7. Why the nulls were predictable

At 110 paired items the confidence interval on a difference in proportions is wide. For a paired design with discordance of the magnitude we observe, the interval on the delta runs from roughly minus 9 to plus 7 points. A genuine three-point harness effect, which is the order the literature reports for modest interventions, cannot be distinguished from zero at this size.

This does not excuse the nulls, it explains them and it changes what a null means. The n=110 comparisons exclude effects larger than their own intervals. They do not exclude smaller ones. Reporting it as a closed route is correct only for effects larger than the interval, which is why the decision notes say "rejected at this sample size" rather than "does not work".

The consequence for anyone repeating this: either accept wide intervals and report them or spend the compute to narrow them. There is no third option that involves believing a three-point difference from a hundred items.

## 8. Relation to current work

Two recent results frame this report.

The first is METR's November 2026 capability update, which finds that models match or exceed skilled humans where the feedback signal is strong and are worse than human experts where feedback is slow or absent or where judgment is required. It also reports that model judges overestimate output quality when the output came from a similarly strong model. Our routing comparisons are consistent with that picture, but they are confounded by the incumbent-rescoring defect and are not evidence for it. The cause of the observed outcomes is unresolved.

The second is ShellBench (arXiv 2611.32946), which evaluates 12 models across 5 harnesses on 100 everyday tasks, finds that model choice matters more than harness choice and reports a harness range of 42.9 to 45.2 pass@1. That is a 2.3-point spread across five production harnesses. Our results are consistent with theirs and narrower in scope: on hard, feedback-rich items with a small model, no other harness intervention we tried established its claimed improvement under its stated criteria, several of those nulls remain confounded or incomplete and the only lever that did was more attempts.

Neither result supports the strong claim that the harness contributes as much as the weights. Both are compatible with a weaker and more useful claim: the harness determines whether a model's existing capability is realised and it cannot manufacture capability the distribution does not contain. On a hard bank, realising it means sampling and filtering.

## 9. Threats to validity

- One model family, one bank, one device class, one language. Nothing here establishes transfer to another domain.
- The bank is derived from a public corpus and inherits its style, its difficulty curve and its test conventions.
- The k=8 gain was measured on the pre-repair bank, so its denominator is restated here rather than re-measured. A k=8 run on the repaired bank has not been executed.
- Hidden tests are our own. A production task with no tests would not permit execution-gated selection at all.
- The development slice is twenty items. Three of the four post-repair intervention comparisons use it and a one-item difference is reported as a one-item difference rather than as a rate.
- The early easy-band results ran on a hosted API model, not the 4B. They are labelled as such and are not pooled with the local results.
- The repaired-bank control was originally recorded from the kernel's printed summary because the platform's output API was rate limited at the time. The per-item file has since been retrieved, ships as `runs/w110-control-items.json` and agrees with the summary; Appendix B describes the recovery.

## 10. Artefacts

- Bank, hard band: 110 items with tests, plus the lint that checks entry-name presence. Semantic solvability is not yet verified.
- Harness: the loop, the routing switch, the sampling policy and the thermal guard.
- Runs: the JSON artefact behind every number in this report, named in Appendix B.

The evidence ledger and the journal are not released. They are internal instruments and they contain candid assessments that are not part of the measurement.

## Appendix A. The eleven ungradable items

mbpp_6, mbpp_18, mbpp_56, mbpp_70, mbpp_164, mbpp_580, mbpp_592, mbpp_630, mbpp_735, mbpp_751, mbpp_797.

## Appendix B. Run artefacts

The k=8 selection result in section 5 is not a separate run. It is computed from the eight attempts recorded in `runs/p017-base.jsonl` and `runs/p017-adapter.jsonl`, with the paired summary in `runs/p017-paired.json`, counting an item solved when any of eight attempts passed its hidden tests, which is an oracle pass@8 ceiling rather than visible-test selection and it was scored on the pre-repair bank. Section 5 restates it on the 99 gradable items and discloses that a repaired-bank k=8 run has not been performed. Stating this so the headline number is not mistaken for an independently executed arm on the corrected denominator.

`runs/ab-bon3-200-1.json`, `runs/ab-bon3-200-2.json`, `runs/ab-bon3-1.json`, `runs/ab-bon3-sub60-1.json`, `runs/p013.json`, `runs/p017-paired.json`, `runs/weights-combined.json`, `runs/p003-hold60.json`, `runs/gepa-test60.json`, `runs/p004r-hold60-rerun.json`, `runs/p009-mem.json`, `runs/local-agent-devpool20.json`, `runs/m1-ctl-20.json`, `runs/m1-route-20.json`, `runs/baseline-fixed-20.json`, `runs/baseline-fixed-ctl-20.json`, `runs/p011-9b-report.json`, `runs/w110-control-summary.json`, `runs/w110-control-items.json`, `runs/p017-adapter-manifest.json`, `runs/p017-base.jsonl`, `runs/p017-adapter.jsonl`.

The runner that produced the repaired control ships as `runs/w110-control.py`, sha256 prefix 8623105c (a prefix, not a full digest) and reproduces the quoted settings exactly: three samples, one round, routing disabled, memory disabled, 240 seconds per task. It predates the delivery fix and writes its per-item JSON only into the kernel working directory, which the platform persists as kernel output. Revision 4 retrieves that file, ships it as `runs/w110-control-items.json` and recomputes 110 items with 17 hidden passes and 0.1545 from the per-item rows. Earlier revisions transcribed the summary from the kernel log because the output was not retrievable at the time; the summary and the per-item file agree.

The record also carries the first-success-index records behind the P-017 comparison. `runs/p017-base.jsonl` and `runs/p017-adapter.jsonl` hold 110 rows each, one row per item giving the attempt at which that item first passed its hidden tests or null if it never did. These are index records, not execution logs and not candidate code: they contain no program text, no visible-test decisions and no reproduction command. They were retrieved independently from the kernel output of the original run, written 2026-11-30T18:04Z and were not reconstructed from any summary. sha256 prefixes 31255d0faf58d6ac for the base file and 398fcf3c2f86e4ae for the adapter file; the adapter manifest carries full digests. The aggregate counts in section 5 were checked against these rows by the author. Adding them does not repair the historical isolation or routing defects and does not establish a deployable selector. Repository copies are pinned by commit at https://github.com/narko4u/wright-harness/tree/597dcb0/runs.

One ledger row is deliberately absent from the table: T5, a single-seed gate demonstration on eight held-out tasks whose own report records that a difference of one task is not evidence either way. It is a test of the acceptance gate, not a route and counting it as a result would have inflated the route count by one.

## References

1. METR. Measuring frontier model capabilities: Q4 2026 update. 20 November 2026.
2. V. Koc et al. ShellBench: what matters more for AI agents, models or harness for everyday tasks. arXiv:2611.32946, November 2026.
3. Cryptography Incident Review Group. Initial assessment of Anthropic's findings on lattice cryptography. Statement 1, 30 November 2026.
4. J. Austin et al. Program synthesis with large language models. arXiv:2108.07732, 2021.
