# Iterative Agent Loop v1.0 — V30.1 Workflow Contract

## Roles
- Planner: selects next phase from structured findings.
- Executor: runs deterministic processing.
- Evaluator: runs named validators and regression cases.
- Critic: classifies failures without lowering severity.
- Refiner: applies only explicit allow-listed patches with authorization references.
- Auditor: checks source fingerprint and source-row lineage.
- Gatekeeper: releases only when validators, reverse audit and regression cases pass.

Roles are explicit interfaces in one provider-neutral process, not seven independent models. No model self-certification is accepted.

## Integrated workflow
The public V30.1 entrypoint is v30core.pipeline. It executes the deterministic beta2 snapshot, then runs bounded iterative validation, critique/planning, authorized refinement, reverse audit and regression smoke tests. The release TSV is exposed only when the loop returns RELEASED.

## Loop State
The returned iterative_loop object contains iteration_id, iteration_count, passed_checks, failed_checks, unresolved_issues, applied_patches, regression_results, release_status and phase trace. It is JSON serializable and should be saved with the audit JSON output.

## Refinement policy
Only findings with an explicit authorized_patch, an allow-listed path and authorization reference can be applied. Cable model, quantity, unit, source rows and lineage are not auto-patched by the generic loop. The current pipeline deliberately blocks unresolved model-rule defects rather than guessing a correction.

## Stop conditions
The loop is bounded by max_iterations=4 and max_no_improvement_rounds=2. Two unchanged rounds stop with BLOCKED/HOLD; reaching the iteration limit returns HOLD. No failed result is promoted to RELEASED.

## Limits
- Deterministic/provider-neutral implementation; no LLM planner or external expert agents are connected.
- State is returned in the audit result; durable database/event-store persistence remains future work.
- Current rule validators cover the implemented reviewed subset only; this is not proof of complete national-standard coverage.