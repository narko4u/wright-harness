# Brief: independent methods review of P-021 and P-022

Prepared 3 December 2026 for a named reviewer. Empire Labs Pty Ltd.

## What is being asked

Two preregistered protocols need a methods and statistics review before either is run. The review is
not a code review and not a presentation review. It is the question of whether the design can support
the sentence that will be printed above its result.

## P-021, selector loss on a repaired benchmark

Question: at eight samples per item, does a selector that picks on visible test score throw away items
the model actually solved?

Design: 110 items, eight independent samples each, fixed seeds, a selector on visible score with ties
broken by shorter program and an oracle that accepts any of the eight. Around 880 attempt rows.

Claim it would support: the difference between selector accuracy and oracle accuracy on the same pool.

What needs checking: the detection floor at n=110, whether the seed set is independent of the P-017
seeds, whether the tie-break rule is fixed before seeing data and whether the denominator can vary
between arms.

## P-022, weight canary

Question: when a declared weight change exists, does behaviour move and does it stay still when the
weights do not?

Design: four arms on 90 greedy text probes hashed exactly. Base twice to test determinism, base with a
different seed argument as a second determinism check, adapter once.

Claim it would support: a behavioural difference between two weight states, with a stated sensitivity of
3.27% of probes at 95% confidence and never equivalence.

What needs checking: whether greedy hashing is a legitimate instrument for that claim, whether the
determinism arms are sufficient given GPU kernel nondeterminism and whether 90 probes is defensible or
whether the protocol should go straight to 200.

## What the review is not

It is not an endorsement of the project, the report or the adapter. It does not require reading the
codebase. Two documents, roughly 150 lines total, plus whatever questions the reviewer wants answered.

## What the reviewer gets

Their name on the protocol as reviewer or a written dissent attached to it, whichever they prefer. If
the design cannot support its claim, the protocol is withdrawn rather than softened and that is stated
in advance so nobody is asked to defend a bad design.

## Time and cost

A few hours for a competent statistician. Fixed fee, no retainer, no confidentiality beyond the two
public documents, which are already on the public mirror and carry no customer data, no personal data
and no credentials.

## Why it matters

Without this, results from either protocol carry a self-review label. That is honest and it is weaker
than a buyer will accept.
