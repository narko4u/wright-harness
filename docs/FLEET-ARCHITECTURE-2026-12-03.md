# Fleet: a large agent controlled from Charlie, at current spend

Written 3 December 2026. Answers one question: can a bigger agent live somewhere with room to grow while
Charlie remains the place it is monitored, directed and stopped, without new funding.

Short answer: yes for the architecture, no for the premise that a datacenter is free. We can run the
control plane on Charlie, run cognition on other people's hardware through free tiers and cheap APIs and
expand by adding workers rather than by buying machines. What we cannot do without money is train a
frontier-scale model or self-host a 200B-plus mixture of experts.

## What is already built and tested

`fleet/fleet.py`, committed with this note, is the control plane. It was run end to end today:

    python3.12 fleet/fleet.py enqueue --kind echo --payload '{"hello":"fleet"}' --est-cost 0.01
    python3.12 fleet/fleet.py work --once
    python3.12 fleet/fleet.py status

Job, result and ledger row all persisted to the private dataset and read back. Three properties are
deliberate:

- **A job is data, not a shell string.** The worker dispatches on `kind` against a fixed table, so a
  compromised queue cannot become arbitrary code execution on a worker.
- **Spend is a gate, not a report.** Every job declares an estimated cost and the controller refuses to
  enqueue past the cap. Current cap: five dollars, set by environment variable.
- **Results are immutable.** A retry writes a new attempt number instead of overwriting evidence.

## The three planes

**Control plane, on Charlie.** Queue, budget, policy, memory, evidence. This is the only place with
credentials that matter. It never runs candidate code.

**Execution plane, anywhere.** Workers pull a job, execute one fixed handler, push a result. A worker needs
one token scoped to one private dataset and nothing else. No inbound ports, no SSH from the internet, no
vault access. Today that can be a Kaggle kernel, a Colab notebook or a second WSL instance. Later it can be
a rented box or a cluster and the controller does not change.

**Evidence plane.** Every job, result and spend entry is written to an append-only record with the worker
identity and a timestamp. That is the part that matters commercially: a distributed agent whose actions are
auditable is the WitnessOS story with a real workload behind it.

## What "big enough" can mean with no new funding

Ranked by how much capability each buys per dollar:

1. **Cheap frontier APIs as cognition.** DeepSeek V4 Flash is around $0.076 per million tokens, so a
   thousand agent turns cost cents. This is the practical way to have a large model think while Charlie
   directs it. It is not free, so the cap matters.
2. **Free GPU tiers as the training and evaluation plane.** Kaggle gives 30 GPU hours a week on a T4 pair
   and a separate TPU allowance; Colab gives a T4 with session limits. Enough for QLoRA on a 4B to 8B
   student, not enough for pretraining.
3. **Google TPU Research Cloud as the expansion path.** Free Cloud TPUs, thousands of chips, application
   based, conditioned on publishing results openly. Our work is publishable and the application is a
   research proposal, not a purchase. This is the only route to a genuinely large free cluster that I can
   find and it should be applied for.
4. **Revenue-funded rental later.** When WitnessOS or the evidence lane pays, the same worker interface
   points at rented GPUs. No rewrite. That is what "room for expansion" has to mean, because a datacenter
   we own is a capital expense no current revenue supports.

## What the harness has to become

The current harness assumes it owns the machine: local model load, local execution, local files. A fleet
harness needs four changes, none of them exotic:

- **Stateless workers.** Every job carries its inputs, including the bank digest and the model pin. Nothing
  is assumed to survive between jobs, because nothing does on a free tier.
- **Idempotent jobs.** A worker that dies mid-run must be safe to retry. Job identity plus attempt number
  makes that checkable.
- **Pinned weights.** The P-021 defect was weights recorded as `unpinned`. In a fleet that is fatal, because
  two workers can silently run different weights and the comparison becomes meaningless.
- **Bounded output.** Results return summaries and hashes, not models. Large artefacts go to the store with
  a digest in the result.

## Honest limits

- Free tiers are not a datacenter. Kaggle sessions end, quotas reset weekly and terms restrict some uses.
  A fleet built on them is burst capacity, not a cluster.
- A 4B to 8B student is what our budget can train. A larger agent can be *directed* from Charlie but not
  *owned* by us until revenue funds hardware.
- Latency between Charlie and a worker is minutes, not milliseconds. That rules out tight interactive loops
  and suits batch jobs: evaluate a band, generate a dataset, train an adapter.
- Security rests on one scoped token and a fixed handler table. That is a real boundary but a thin one and
  it should be reviewed before any worker runs untrusted code.

## The next three workers

1. `eval_band`: run the harness over a band with a pinned model and bank digest, ship the per-item file.
2. `gen_teacher`: sample solutions from a frontier API within a token budget, execute, keep verified traces.
3. `train_lora`: QLoRA a student on verified traces, ship the adapter digest and a manifest.

Each is a fixed handler, each bounded, each reproducible from its job record. When all three exist, the
loop described in the strategy note is a pipeline rather than a series of manual runs.
