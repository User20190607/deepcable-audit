# V30.1 Recurrent Computation and KV Memory Research Roadmap

## Purpose

Record a three-layer research model inspired by looped/recurrent Transformer work. This is an architectural roadmap, not a claim that the current V30.1 runtime implements a Looped Transformer.

## Three layers of the idea

| Layer | Core cognition | Meaning | V30.1 interpretation |
|---|---|---|---|
| 1. Parameter reuse | A loop repeatedly executes the same parameterized module | The same learned transformation is applied more than once; parameters are shared across iterations | Research target for a future model-level recurrent module. The current Agent Loop does not share Transformer weights. |
| 2. Extra computation depth | Repeated execution adds effective computation steps | The representation can be refined through multiple recurrent transitions without adding a new independent parameter set at every step | Potential future reasoning/refinement capability. Must be measured against added latency and compute. |
| 3. KV Memory | Reuse intermediate attention state across iterations | Key/Value states may be retained and made available to later attention operations, reducing repeated work or carrying information forward, depending on the architecture | Research target for recurrent context/state management. It is not equivalent to the current Experience Memory or ordinary conversation history. |

## Important technical distinctions

### Model loop vs Agent loop

- **Model loop (Layer 1/2):** recurrence occurs inside the neural network. A shared-weight Transformer block is applied repeatedly to hidden representations.
- **Agent loop (current Level 2):** an external controller observes findings, chooses an allow-listed tool, executes it, validates the result, and continues or stops. Different tools may have different implementations and parameters.
- The two loops operate at different abstraction levels and should not be conflated.

### KV cache vs KV Memory

In a standard autoregressive Transformer, a KV cache stores attention keys and values for previously processed tokens so later decoding steps do not need to recompute them. In recurrent or looped architectures, designers may choose to carry, reuse, update, gate, or selectively expose attention state across recurrent iterations. The exact behavior is architecture-specific.

Therefore, “KV Memory enables selective reuse of intermediate computation across rounds” is a useful high-level research intuition, but it must not be treated as a universal property of every Transformer loop. A design must specify:
- what produces the K/V states;
- whether K/V are shared, appended, updated, gated, or read-only;
- which iterations/layers may read them;
- how positions, masks and sequence boundaries are handled;
- memory limits, eviction and reset policy;
- whether reuse changes outputs or only reduces recomputation;
- how correctness and quality are evaluated.

### KV cache is not Experience Memory

- **KV cache/memory:** model-internal attention state, typically runtime/transient and architecture-specific.
- **Experience Memory:** explicit external records of user corrections, decisions, provenance, rule candidates and linked tests; persistent and auditable.
- **Context Router:** selects which explicit rules and records to load for a task.
These may cooperate, but they solve different problems and must have separate schemas, lifecycles and evaluation.

## Staged adoption in V30.1

### Stage A — now: document and preserve the conceptual boundary
- [x] Record the three-layer model.
- [x] Distinguish model loop, Agent Loop, KV cache/memory and Experience Memory.
- [x] Keep Level 2 as the active engineering priority.
- [x] Defer model architecture changes until Level 2 has end-to-end evaluations.

### Stage B — Level 2 foundations
- [ ] Complete typed cable-tool contracts and allow-listed tool execution.
- [ ] Integrate Context Router with stable rule IDs and rulebook hash.
- [ ] Implement auditable Experience Memory with human adjudication and test-linked promotion.
- [ ] Replay adjudicated Golden Dataset cases end-to-end.
- [ ] Measure task success, correction rate, regression rate, tool calls, latency and cost.

### Stage C — Level 3 model-loop experiments
- [ ] Select a suitable open recurrent/looped Transformer implementation or research harness.
- [ ] Establish a non-looped baseline and a shared-weight looped baseline.
- [ ] Compare fixed iteration counts and adaptive stopping.
- [ ] Measure quality vs compute/latency; verify that additional iterations produce useful refinement.
- [ ] Keep all experiments outside the production V30.1 cable release path until evidence supports promotion.

### Stage D — KV reuse experiments
- [ ] Define the exact recurrent K/V state semantics for the selected architecture.
- [ ] Compare no-cache, conventional decoding KV cache, and recurrent cross-iteration K/V reuse as distinct baselines.
- [ ] Test attention masks, positional encoding, state reset, batch isolation and memory growth.
- [ ] Measure memory footprint, recomputation saved, latency, output quality and failure modes.
- [ ] Add ablations to determine whether gains come from recurrence, K/V reuse, or both.

## Evaluation principles

A successful loop is not merely a model that runs more times. It must demonstrate measurable improvement or equivalent quality at lower cost under controlled comparisons.

Required metrics include:
- task and Golden Dataset accuracy;
- rule-violation and false-rewrite rates;
- quantity conservation and audit-lineage invariants;
- number of recurrent iterations / agent actions;
- wall-clock latency and token/compute cost;
- peak memory and KV-state growth;
- stability across batch boundaries and repeated runs.

## Non-goals and safety boundaries

- Do not use model-internal KV state as a replacement for explicit, auditable business rules.
- Do not let recurrent state bypass provenance, authorization, HOLD/BLOCK or release gates.
- Do not assume KV reuse is always beneficial; stale or incorrectly scoped state can contaminate a new batch.
- Do not claim Level 3 or KV Memory is implemented in the current V30.1 runtime.
