# Strategy pivot, 3 December 2026

Written after three instrument failures in one week and a survey of the current landscape. The question is
not how to make Wright better. It is what a two-person lab with free GPU hours and a small API budget can
do that compounds.

## What the landscape actually looks like now

- **GLM-5.4** (Z.ai, 23 November 2026) is the first flagship built on a Loop Transformer: 28 layers of a
  750B base run twice, with weight sharing and a hybrid KV cache. Z.ai reports intelligence comparable to
  2T to 3T parameter models and a 10 to 14 percent drop in thinking tokens because depth moves into the
  loop. Weights are promised after safety hardening and it is not runnable by us at 750B. The lesson is
  architectural, not a download.
- **The open frontier is MoE and huge.** Artificial Analysis currently ranks Kimi K3.1 Pro and Amazon Ergo
  at the top of open weights, followed by Tencent Hy4 and DeepSeek V4.1 Flash. DeepSeek V4 Flash 0731 is
  284B total with 13B active, a 1M context and an API price around $0.076 per million tokens.
- **The small open tier is where we can actually train.** Qwen3.8 27B is the strongest small model listed
  and still needs more memory than a T4. A 4B to 8B student under QLoRA is our realistic training target.
- **The compute story is inference, not training.** Epoch AI measured agentic inference capacity growing
  4.6 times in a year against 2.6 times for 8-bit compute. Agents are getting cheaper to run faster than
  models are getting cheaper to train.
- **Frontier models still fail at real work.** Epoch's November report found that none of six frontier
  models, including the two that top their index, met an employee standard on real research tasks. The gap
  is reliability over long horizons, not raw benchmark score.

## Why the current path hit the wall

Three separate explanations and all three are ours:

1. **Power.** At 110 paired items the detection floor is about 7.6 points. Every harness effect we have
   looked for is smaller than that. We have been running experiments that could not see their own answer,
   then writing careful prose about the null.
2. **Instrument.** The 27B build failed four times, the routing nulls were confounded by an incumbent
   rescoring defect and P-021 scored selection and grading on the same test file. In all three the model
   was not the binding constraint.
3. **No data engine.** We have been trying to get capability out of a 4B by changing prompts and loops.
   The cheaper known route is to buy capability in tokens from a strong teacher, verify it by execution and
   distil it into a student we can run.

None of these is fixed by a better open model. A bigger base helps only if the experiment can see the
difference and the data exists to move it.

## The three structural routes, costed

**A. Scale.** More parameters and more pretraining compute. Frontier labs spend billions per year. Not
available to us at any horizon and not worth pretending otherwise.

**B. Test-time compute and search against a verifier.** Sample many attempts, let a verifier pick or let a
search procedure like AlphaEvolve style program search improve candidates. Cheap per query and it only
works in domains with cheap automatic verification. Code is the best such domain outside mathematics.
Ceiling is set by the base model: if no attempt succeeds, no search recovers it.

**C. Self-improvement and distillation loops.** A strong model proposes, an executor verifies, verified
traces become training data or archive entries and the loop repeats. The Darwin Godel Machine showed the
pattern at agent level, with empirical selection rather than proof. DeepSeek's R1 distillation line showed
that verified reasoning traces transfer into much smaller models. This is the only route where our
comparative advantage, which is building honest verifiers and evidence, is the core asset rather than a
side activity.

**D. Architectural depth.** Looped or recurrent depth buys reasoning per parameter. Z.ai validated the idea
at 1B, 4B, 30B and 750B before shipping it, which means the small-scale version is real. This is the most
interesting new lever of the three and the only one where a small lab could produce a genuine result. It
also needs continued pretraining, which is a larger spend than anything we have done.

## Recommended strategy

Stop trying to beat the harness. Build the data engine, keep the verifier honest and let the loop be the
product.

Four bets, in order, each with a kill rule:

1. **Split the bank properly.** Development tests and holdout tests sharing no file, with per-item test
   counts so the outcome is partial credit rather than pass or fail. This fixes the P-021 defect and raises
   statistical power without a single GPU hour. Kill rule: none, it is a prerequisite.
2. **Distil a verified teacher into a 4B.** Generate 8,000 solutions with a frontier open model on the
   development split, execute every one, keep only the verified traces, then QLoRA the student. Evaluate on
   a 400-item holdout with partial credit, where the floor is about 4 points rather than 7.6. Estimated
   cost: under $20 of API and one free GPU day. Kill rule: if the student does not beat its own baseline by
   the predeclared floor, the distillation route is dead at 4B and we say so.
3. **Run a small self-improvement archive.** Twenty harness variants proposed against the holdout, each
   accepted only on measured improvement, archive retained so later variants can branch. Cost under $5.
   Kill rule: fewer than two variants clearing the floor ends the agent-level loop as a research line.
4. **Only then consider looped architecture.** If 2 and 3 produce measurable gains, the next question is
   whether looped depth multiplies them. That is a pretraining spend and a separate decision.

## What we stop doing

- Harness micro-tweaks measured on 110 items. The instrument cannot see them.
- Report revisions without new data behind them.
- Claims about fine-tuning at n=110, where the floor is wider than the effect anyone expects.
- Treating a bigger open model as a strategy. It is an input, not a plan.

## What this is not

It is not a route to AGI. It is the cheapest known route to a measurable capability gain that a stranger
can reproduce, in a domain where verification is cheap. If the loop works, the asset is the verified data
and the verifier, not the model. If it does not, we will have learned that at a cost of about twenty
dollars and a week, which is the correct price for finding out.
