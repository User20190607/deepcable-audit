# Regression Corpus

This directory will contain reviewed, executable golden cases.

## Admission requirements

Each case must include:

- stable case ID
- raw input and expected normalized output
- expected status/findings
- provenance and evidence reference
- scope (global, project-bound or batch)
- review status

Historical assistant output is not automatically ground truth. Prefer explicit user corrections, user-confirmed rules, source documents and independently verified standards. Ambiguous cases must remain pending and must not be used as automatic-correction tests.

## Initial candidate themes

- WD/PVC material conflict and exact authorized mapping
- WDZBN versus WDZCN prefix isolation
- RV voltage profiles and section boundaries
- RVS/RYJS pair notation boundaries
- BYJ 100 m packaging and color allocation
- single-core wire versus multi-core cable parsing
- batch isolation and explicit merge behavior
- Decimal conversion and aggregation conservation
- TSV-5 five-column output
- project mapping activation authorization

These are themes only; no expected result is asserted until each case is reviewed.

## Executable baseline characterization

- Frozen beta2 source: `v30core/compat/beta2_engine_snapshot.py`
- Case manifest: `cases/beta2-known-findings.jsonl`
- Tests: `test_beta2_baseline.py`

These tests characterize archived beta2 behaviour. A passing defect-characterization test means the known defect was reproduced, not that it is acceptable. See `../../docs/P0-B_REGRESSION_EVAL_REPORT.md`.

## Historical Error Regression Dataset (HERD)

The dedicated, evidence-linked historical error corpus lives at `../datasets/historical_errors/`.

- Adjudicated cases: blocking regression expectations.
- Legacy defect observations: characterization of pinned historical behavior only; reproducing an old defect is never a current pass condition.
- Pending-review candidates: non-blocking; excluded from correctness scoring and automatic mapping.

Integrity tests: `test_herd_dataset_integrity.py`. See `../../datasets/historical_errors/README.md` for admission, evidence, scope, privacy and lifecycle rules.

A production bug fix must add or update a HERD case in the same change. HERD complements the adjudicated Golden Dataset; neither replaces the other.
