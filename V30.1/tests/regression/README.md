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

## GB/T 19666 characteristic registry

The GB/T 19666—2019 Tables 1–3 characteristic combinations are registered in `v30core/rules/gbt19666_characteristic_registry.json`, documented in `docs/GBT_19666_2019_CHARACTERISTIC_RULES.md`, and covered by `test_gbt19666_registry.py`. The two Table 3 B-category NS source spellings (`WDBZNS`, `WDUBZNS`) are preserved as source anomalies and excluded from the automatic whitelist; rule-order-derived candidates (`WDZBNS`, `WDUZBNS`) remain pending official clarification. No silent correction is permitted.
