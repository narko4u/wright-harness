# Weight-space programming and the verifier lane

Note EL-NOTE-2026-12-03, 3 December 2026. Empire Labs Pty Ltd.

## 1. The claim

On 2 November 2026 MIT CSAIL published *Sparks of Weight-Space Programming*. The page states
"Not published yet" and "No DOI yet", so this is a preprint and is treated as one here.

The claim is that a frontier model can read and write neural network weights as a program. Three
results are reported. Given raw tensors and no tools, GPT-6 Astra named the game a small network was
trained to play at 99% reported confidence. Given only a game's rules, it wrote from scratch small
game-playing networks that outplayed networks trained with PPO for 100 million steps. Given
Qwen3.5-0.8B, it edited 0.016% of the weights and moved MATH-500 from 7.9 to 48.1 and IFEval from 21
to 62. The authors also report the boundary honestly: on Gemma 3 270M, which rarely loops, the same
method could not improve mathematics. Their phrasing is that an edit can remove an obstacle hiding an
ability but cannot add one the model lacks.

## 2. What survives scrutiny

Three independent examinations reduce the claim without destroying it.

Cyera reverse engineered the Breakout network by hand and found a 15-line Python program of threshold
gates, AND, OR, NOT and comparators, matching the network on all 4,400 possible frames with identical
scores. Only 815 of 20,486 parameters are non-zero. They characterise the method as exploit
engineering: know your primitives, chain them into a payload.

Nathan Barry showed the Qwen edit is a rank-1 change along a single residual-stream direction and that
choosing the per-column coefficients is a linear program. Astra spent about eight hours searching for a
solution that an LP finds in about a minute, with eight times fewer weights changed. A random direction
does nothing and a heuristic direction that never involves an LLM also works.

Lex Toumbourou ran the MNIST version and reached about 90% accuracy with hand-written weights, level
with Adam after fifty steps, by constructing digit templates, loop and hole detectors and stroke
endpoint detectors. That is the hand-crafted feature pipeline LeCun described as the prior state of the
art in 1998.

The durable finding is therefore narrow and real: a general model can now act as an optimiser over a
program whose substrate is weights, from raw numbers, within a bounded number of forward passes. The
frame "sparks" overstates it. The frame "a new kind of compiler and a new kind of attack surface" does
not.

## 3. Why it lands on our problem

The Wright report rests on a distinction between the model and the harness. Weight-space programming
erodes that distinction from the other side. If a model can write weights from reasoning, then a
capability change has at least three possible causes: a different checkpoint, a different harness or a
deliberate edit to the weights of the same checkpoint. Two of those three were already measured. The
third had no instrument at all.

That is an evidence problem before it is a machine learning problem and it is our lane. A number
without weight provenance is now ambiguous in a way it was not two years ago. The same technique also
runs in the other direction: a method that writes weights deliberately can write a trigger
deliberately. A one-shot backdoor in a vision-language model has already been demonstrated using this
family of methods.

## 4. What changed in the instrument today

The harness run key now carries weight provenance. `--model-revision` records the checkpoint revision
actually loaded, `--adapter` streams a checkpoint or adapter file into sha256 and an absent pin is
recorded as `unpinned` rather than omitted, because a missing field reads identically to an unexamined
one.

Verification, run against the real artefact rather than a fixture: the P-017 adapter hashes to
`d2fb5e717c2c1d0b` over 132,187,888 bytes, which matches `runs/p017-adapter-manifest.json` exactly. The
seam suite is now fourteen checks, all passing, including that two different weight files produce two
different run keys and that a revision change alone changes the key.

This does not make a run trustworthy. It makes an untrustworthy run visible, which is the smaller and
more honest claim.

## 5. What would settle the open question

The unresolved question is whether a weight edit is reproducible and detectable at our scale. The cheap
test is not a new model, it is a hash chain plus a behavioural canary: pin the base revision, record the
digest of every adapter and run a fixed canary set before and after any weight change. If the canary
moves when the digest moves and only then, the edit is attributable. If it moves without a digest
change, the instrument is broken. If the digest changes and the canary does not, the edit is inert.

That test costs forward passes on hardware we already have, not training. It is not scheduled and it is
not approved. It is written down here so that the next person cannot quietly assume the answer.

## 6. Standing position

Weight-space programming is real, narrower than its framing and directly relevant to assurance rather
than to capability. Our position is that any capability claim published from this laboratory names the
weights it ran: model identifier, revision, adapter digest and the bank digest. Where that is
impossible, the claim says so in the same sentence.

No revision of the technical report is implied by this note. The report's existing isolation and
provenance limitations stand and this note does not repair them.
