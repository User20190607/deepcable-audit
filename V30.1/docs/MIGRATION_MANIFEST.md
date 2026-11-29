# V30.1 Migration Manifest

## Source baseline

| Asset | Source | Treatment |
|---|---|---|
| Deterministic runtime | `archive/V30/beta2/src/v30_cable_engine.py` | Preserve as immutable baseline; port/refactor only with tests |
| Rulebook | `archive/V30/beta2/rulebook/rulebook.json` | Preserve original declarations; validate and migrate explicitly |
| Implementation report | `archive/V30/beta2/V30.0-beta2-implementation-report.md` | Authoritative record of beta2 claims and known gaps |
| Replay audit | `archive/V30/audit/REAL_REPLAY_AUDIT_REPORT.md` | Use as audit input; do not assume every historical output is ground truth |

## Known baseline gaps from beta2 report

- Full V29.1 state machine incomplete.
- Quantity vector incomplete.
- P14 incomplete.
- Full model grammar incomplete.
- Real seven-expert model service incomplete.
- Complete regression corpus incomplete.
- `STRUCT-TWIST-PAIR` has a documented conflict between n×2×S and the earlier two-core notation constraint; scope must be resolved before auto-rewrite.
- `RYJYP` candidate lacks a voltage profile.
- Building-wire voltage profile has an uncovered section interval.
- Six standards are marked STANDARD_VERIFIED in the uploaded rulebook, but beta2 report says source texts/evidence were not supplied for independent verification.

## Gates

### P0-A Rule Registry
- [x] Canonical structural validator in `v30core/rules/registry.py`
- [x] Stable unique rule IDs
- [x] Provenance and scope validation
- [x] Duplicate-ID detection and conservative exact-condition conflict detection
- [x] Dependency closure, missing-dependency detection and cycle detection
- [x] Rulebook version and deterministic SHA-256 content hash
- [x] Dependency-aware loading of active rules
- [x] GitHub Actions compile + unit-test workflow
- [ ] Legacy beta2 rulebook migration and reviewed rule-by-rule import
- [ ] Semantic conflict review beyond exact structural matches

### P0-B Regression Evals
- [x] Frozen beta2 runtime snapshot pinned to source SHA
- [x] Ten named audit cases recorded in JSONL with evidence basis
- [x] Fifteen executable baseline characterization/control tests
- [x] CI runs registry and beta2 regression suites
- [x] Machine-readable test execution is available from GitHub Actions
- [ ] User-adjudicated golden expected outputs from raw source rows
- [ ] Property-based tests for quantity conservation, packaging and colour allocation
- [ ] Broader adversarial grammar/prefix corpus
- [ ] Candidate-fix tests that require known defects to be corrected

### Iterative Agent Loop v1.0
- [x] Explicit Planner, Executor, Evaluator, Critic, Refiner, Auditor and Gatekeeper role boundaries
- [x] LoopState with iteration_id, result, passed/failed checks, unresolved issues, patches, regression results and release status
- [x] Bounded iteration and two-round no-improvement stop condition
- [x] Authorized allow-listed refinement only; no automatic cable model/quantity edits
- [x] Source fingerprint and row-lineage reverse audit
- [x] Regression smoke tests executed inside the gated pipeline
- [x] Integrated into v30core.pipeline; blocked output withheld
- [ ] Durable event-store persistence and recovery
- [ ] Optional model planner adapter behind strict schema validation
- [ ] Typed production cable-domain tool contracts and telemetry

### Legacy Level 2 Agent Loop Kernel
- [x] Bounded observe-plan-act-validate orchestration kernel
- [x] Explicit allow-list for tools
- [x] Revalidation after each tool action
- [x] Maximum-step and repeated-action guards
- [x] HOLD on planner stop or unresolved findings
- [x] Five orchestration unit tests
- [ ] Typed cable-domain tool contracts (parse/normalize/aggregate/audit/render/release)
- [ ] Context Router integration and rulebook-hash trace
- [ ] Correction event memory and adjudication lifecycle integration
- [ ] Golden Dataset end-to-end replay
- [ ] Optional model planner adapter behind strict schema validation
- [ ] Production telemetry, idempotency and recovery tests

### P0-C Rule Coverage, Independent Validation and Reverse Audit
- [x] Rule Coverage Matrix for governed product families present in the source batch
- [x] Independent serialized-output prefix validator
- [x] Independent RYSP/RYYSP pair-structure validator
- [x] Reverse source-to-output lineage audit with Decimal aggregate checks
- [x] REG-PREFIX-001: known-bad RYY output must BLOCK; corrected five-family output must PASS
- [x] Regression suite added to GitHub Actions
- [x] Integrate all three gates into the V30.1 `v30core.pipeline` release path
- [x] Withhold release TSV (`tsv5: null`) and return exit code 2 when any mandatory gate blocks
- [ ] Expand matrix from the five user-confirmed RYY/RYS/RYSP/RYYP/RYYSP families to the complete reviewed rule registry
- [ ] Add adversarial tests for model-family collisions and incomplete source lineage

### Level 3 Research — Recurrent Computation and KV Memory
- [x] Three-layer research model documented: shared-parameter loop, extra computation depth, recurrent KV-state reuse.
- [x] Model-level loop distinguished from external Agent Loop.
- [x] KV cache/memory distinguished from explicit Experience Memory and Context Router.
- [x] Evaluation and safety criteria documented; implementation deferred.
- [ ] Complete and measure Level-2 end-to-end workflow before Level-3 experiments.
- [ ] Establish non-looped vs shared-weight looped Transformer baselines.
- [ ] Run controlled KV-state reuse ablations with memory, latency and quality measurements.

### P1 Experience Memory
- [ ] Append-only correction event
- [ ] Candidate status and reviewer decision
- [ ] Rejected candidates retained with rationale
- [ ] Promotion requires linked tests

### P1 Context Router
- [ ] Task classification
- [ ] Dependency-aware rule loading
- [ ] Run trace records loaded rule IDs
- [ ] No missing required rule can silently pass

### P2 Quantity Vector and Aggregation
- [ ] Demand, reviewed, purchased, supplied and remaining quantities separated
- [ ] Unit conversions explicit and Decimal-based
- [ ] Reversible source-row lineage
- [ ] Color and packaging constraints checked independently

### P3 Release
- [ ] Release Gate covers all required invariants
- [ ] CI executes full regression suite
- [ ] Release report records commit, runtime, rulebook hash and test result

## Current execution status

- V30.1 branch created from `main`; main remains unchanged.
- P0-A registry implementation committed under `V30.1/v30core/rules/`.
- P0-B baseline characterization committed: frozen beta2 snapshot, 10-case JSONL manifest and 15 executable tests.
- GitHub Actions run # for P0-B completed successfully; see [execution report](P0-B_REGRESSION_EVAL_REPORT.md).
- Nine registry unit tests are defined.
- GitHub Actions run #1 completed successfully for Python compilation and registry unit tests.
- The beta2 rulebook has **not** yet been migrated into the canonical registry. Its legacy sections remain archived and authoritative until individually reviewed.
- P0-B is partially complete: beta2 defects are reproducibly characterized in CI; one image-backed golden case has been user-adjudicated; broader corpus and candidate-fix tests remain outstanding.
- Iterative Agent Loop v1.0 committed under `V30.1/v30core/iterative_agent_loop.py` and integrated into `v30core.pipeline`; roles are deterministic interfaces, not seven independent agents. No LLM planner or persistent event store is connected.
- Level 3 recurrent computation/KV-state roadmap documented under `V30.1/docs/RECURRENT_COMPUTATION_AND_KV_MEMORY_ROADMAP.md`; no model-level loop or recurrent KV Memory is implemented in the current runtime.
- P0-C validation modules and RYY omission regression case committed; CI integration added.
- P0-C.1 release-path integration completed through `v30core.pipeline`; integration regressions cover blocked RYY output, corrected WDZ-RYY release and duplicate source IDs. GitHub Actions passed.
- No production-ready claim is made.
