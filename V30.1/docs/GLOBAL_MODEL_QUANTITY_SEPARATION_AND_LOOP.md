# V30.1 Global Model–Quantity Separation and Iterative Loop

## Status

This is a global architecture constraint for every product family and every batch, not a special-case rule for twisted-pair cables.

## Non-negotiable invariant

Model Transformation may change model fields only. Quantity Transformation may change quantity fields only. The two transformations must have separate Rule IDs, audit records, deterministic execution paths and validation results. Aggregation may only consume validated model and quantity outputs.

Canonical Registry ID: `MODEL-QUANTITY-SEPARATION-001`.

## Mandatory execution cycle

1. Initialize: freeze the raw batch, row IDs, scope and input fingerprint.
2. Execute: run model normalization and quantity conversion as separate stages.
3. Validate: independently check model correctness, quantity arithmetic, field isolation and aggregation.
4. Critique: classify rule errors, arithmetic errors, field-crossing mutations, evidence gaps and lineage defects.
5. Refine: apply only authorized, targeted patches.
6. Re-execute: rebuild affected results from immutable raw inputs or a recorded pre-conversion snapshot. Never apply a multiplier to an already converted quantity.
7. Reverse Audit: trace every output to its source rows and verify exactly-once lineage and quantity reconciliation.
8. Regression: run all relevant Golden Regression cases, including negative cases.
9. Release Gate: release TSV-5 only if every mandatory gate passes. Otherwise BLOCK/HOLD.

## Loop integrity

- Every iteration records iteration ID, input/result fingerprints, passed and failed checks, unresolved issues, applied patches, regression results and release status.
- A repeated check without a state change is not an improvement and must not be reported as one.
- Stop after the configured maximum iterations or two consecutive rounds without substantive improvement. Keep the result blocked or on hold.
- A validator PASS is evidence only for the checks it actually executed. Never infer that a missing validator passed.
- Model and quantity transformations are not rerun on the previous output. Re-execution starts from immutable raw input to prevent duplicate conversion.

## Current V30.1 enforcement

- `v30core.validation.transformation_separation_validator.validate_model_quantity_separation` checks audit-field isolation, Decimal arithmetic and source-row lineage.
- `v30core.pipeline._validation_findings` invokes the separation validator as part of the mandatory iterative release validators.
- `v30core.iterative_agent_loop.run_iterative_loop` records validation, planning, refinement, reverse-audit, regression and gate decisions.
- Unauthorized model or quantity repairs are not applied automatically; unresolved findings remain BLOCK/HOLD.
- The four-core RVS/RYJS/RYS case is one concrete regression proving the two-rule design: model expression `2×S`; quantity multiplier `Decimal(2)`.

## Known implementation boundary

The current generic Loop supports authorized metadata patches and repeats mandatory validation. It does not yet provide a general-purpose autonomous patch planner for arbitrary model or quantity transformations. Such changes require explicit authorization and deterministic re-execution from the original batch. The workflow must HOLD rather than pretend an unresolved error was fixed.

## Tests

`tests/unit/test_transformation_separation_validator.py` verifies independent audit contracts, cross-field mutation rejection, Decimal arithmetic and lineage integrity. Runtime alignment registers this global rule and its executable test references.

## Quantity breakdown evidence is a mandatory Loop validator

`QUANTITY-EVIDENCE-AUDIT-001` is registered globally. Each source row may carry `quantity_evidence` with `components`, `operator=sum`, `stated_total`, optional original `unit`, `source_type` and `source_ref`. If a visible calculation has been identified, set `quantity_evidence_required=true`; missing or unreadable evidence remains HOLD. The deterministic and independent Decimal validators run in every mandatory release-validation iteration. They reconcile component sum, stated total and original source quantity, then verify evidence survives aggregation exactly once. Any arithmetic mismatch or broken lineage blocks TSV-5. Re-execution never edits the original evidence.
