# V30.1 Upgrade Workspace

V30.1 is an incremental upgrade built on the archived V30.0-beta2 implementation.

## Baseline

- Runtime source: `archive/V30/beta2/src/v30_cable_engine.py`
- Rulebook source: `archive/V30/beta2/rulebook/rulebook.json`
- Implementation report: `archive/V30/beta2/V30.0-beta2-implementation-report.md`
- Baseline status: runnable beta prototype; **not production-ready**.

The archived baseline remains immutable during V30.1 work. New implementation must be made under this directory and promoted only after tests pass.

## Upgrade sequence

1. P0 — Rule Registry: schema, stable IDs, provenance, scope, status, versioning, dependency and conflict checks.
2. P0 — Regression Evals: golden cases, regression runner, adversarial and invariant tests.
3. P1 — Experience Memory: correction capture, review states, promotion workflow.
4. P1 — Context Router: dependency-aware rule loading and run trace.
5. P2 — Quantity Vector and reversible aggregation.
6. P3 — Expert routing and release hardening.
7. Level 2 — Bounded Agent Loop: observe → plan → allow-listed tool → validate → continue/HOLD.
8. Level 3 — Shared-weight Transformer Loop and recurrent KV-state research (deferred until Level 2 is measured; see `docs/RECURRENT_COMPUTATION_AND_KV_MEMORY_ROADMAP.md`).

## Non-negotiable invariants

- Decimal-only arithmetic for quantities and money.
- LLM output is not a source of deterministic calculations.
- User instructions, verified standards, project mappings and provisional experience remain distinct provenance classes.
- Project mappings require explicit project/batch scope and authorization.
- Batches remain isolated unless explicitly merged.
- Every transformation remains traceable to source rows.
- HOLD/BLOCK/INCOMPLETE findings prevent release.
- No production-ready claim without executable tests and evidence.

## Current status

- P0-A Rule Registry: implemented; structural and dependency checks are covered by nine unit tests.
- GitHub Actions: Python compile and registry unit-test job completed successfully.
- P0-B beta2 baseline characterization: implemented; 15 executable tests pass in CI. One image-backed user-adjudicated golden case is recorded; broader golden corpus and candidate-fix tests remain outstanding.
- Iterative Agent Loop v1.0: seven role boundaries (Planner, Executor, Evaluator, Critic, Refiner, Auditor, Gatekeeper), bounded stateful iteration, authorized-only refinement, reverse audit and regression smoke tests are implemented. The V30.1 public pipeline now runs through this loop; unresolved RYY-prefix defects remain BLOCKED. No autonomous LLM planner or durable database is connected.
- Rule Coverage Matrix, Independent Validator and Reverse Audit: implemented as separate validation modules; REG-PREFIX-001 reproduces the RYY missing-WDZ failure and checks corrected output.
- Mandatory Voltage Completeness Matrix v2.0: `v30core.validation.voltage_matrix` transcribes `references/voltage.md`, V29.1 M4 and the migrated V30 rulebook with explicit precedence; the deterministic core parser uses the same locked profiles. Explicit source voltage is audited, exact authorized project overrides are scope-bound, small-section power cable and ambiguous thresholds HOLD. A separate `voltage_independent_validator.py` runs inside the iterative release gate. See `docs/VOLTAGE_COMPLETENESS_MATRIX.md`.
- P0-C.1 Release Gate Integration: `v30core.pipeline` is now the V30.1 gated entrypoint. It runs the deterministic core, Rule Coverage Matrix, Independent Validator and Reverse Audit; blocked runs return `tsv5: null` and the CLI does not write a release TSV. The archived beta2 CLI remains baseline-only.
- Level 3 research roadmap: documents shared-parameter recurrence, added computation depth and architecture-specific KV-state reuse; these are research targets, not implemented runtime features.
- P0-B report: `docs/P0-B_REGRESSION_EVAL_REPORT.md`.
- Legacy beta2 rulebook migration: pending review; archived source remains unchanged.
- V30.1 is still an upgrade-in-progress, not production-ready.
