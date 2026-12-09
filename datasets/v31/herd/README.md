# V31 HERD — Historical Error Regression Dataset

This dataset is migrated from V30.1 PR #14 without changing the 24 case records.

## Contents

- 16 `ADJUDICATED` cases: approved regression-oracle candidates.
- 5 `DEFECT_OBSERVATION` cases: characterize pinned legacy Beta2 behavior only.
- 3 `PENDING_REVIEW` cases: excluded from correctness scoring and blocking behavior.

## Important execution boundary

The V31 test currently validates dataset integrity, case identity, provenance, scope, status classification, and source-asset hashes. It does **not** yet execute all 16 adjudicated cases against the V31 parser or runtime. The manifest therefore marks semantic runtime execution as `NOT_YET_WIRED`.

The `execution.blocking` field is retained from the source dataset as an admission classification for future regression integration. It must not be interpreted as proof that a corresponding V31 runtime test is already executing.

## Evidence and authorization rules

- Assistant output alone is not a correctness oracle.
- Keep global, project, batch, standard-parse-only, and unresolved scopes separate.
- Parsing support does not authorize model mapping.
- Do not promote pending cases to blocking tests without evidence review.
- Legacy defect observations are not current expected behavior.
- Every future defect fix should add or update a HERD case.

## Privacy

Raw customer workbooks, raw chat exports, and private source images are not included. Keep source locators and hashes; do not add original customer files to this public repository.

## Provenance

Source: `V30.1/datasets/historical_errors/`, branch `feat/v30.1-herd-v1`, PR #14, commit `be0bb1bad017a86b40b9b17a277c1a1dbffb4d63`.

The three JSONL case files are copied byte-for-byte. Their original Git Blob SHA values are pinned in `manifest.json` and verified by the V31 integrity test.
