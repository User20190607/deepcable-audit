# Iterative Agent Loop v1.0 — V30.1 Workflow Contract

## Roles
- Planner: selects the next phase from structured findings; cannot alter source data.
- Executor: invokes deterministic processing.
- Evaluator: runs named validators and regression cases.
- Critic: classifies findings without lowering severity.
- Refiner: applies only explicit allow-listed patches with authorization references.
- Auditor: checks source fingerprint and row lineage against the initial snapshot.
- Gatekeeper: releases only when validators, reverse audit and regression tests pass.

Roles are explicit interfaces in one provider-neutral process, not seven independent models. No model self-certification is accepted.

## Workflow
Initialize → Execute → Validate → Critique → Plan → Refine → Revalidate → Reverse Audit → Regression → Release Gate.

The loop is bounded by max_iterations and max_no_improvement_rounds. LoopState retains iteration_id, current_result, passed_checks, failed_checks, unresolved_issues, applied_patches, regression_results and release_status.

## Refinement policy
Only findings with an explicit authorized_patch, an allow-listed path and an authorization reference can be applied. Cable model, quantity, unit, source rows and lineage are not auto-patched by this generic loop. Missing evidence or unresolved engineering judgement returns HOLD/BLOCK.

## Release integration
The V30.1 pipeline runs the loop after deterministic execution. Existing mandatory validators are named checks. The release TSV is exposed only when loop status is RELEASED.

## Limits
- Deterministic/provider-neutral implementation; no LLM planner or external expert agents are connected.
- Loop state is returned as JSON-serializable data; durable database/event-store persistence remains future work.
- This does not imply complete national-standard coverage.