# Golden Dataset v0.2

## Purpose

Evidence-backed, user-adjudicated evaluation corpus for V30.1. Historical assistant outputs are never gold labels without matching user confirmation or authoritative source evidence.

## Trust hierarchy

1. Explicit user correction/confirmation tied to an identifiable source row.
2. User-approved final list for the same batch, with source lineage.
3. Contract / drawing / technical agreement, with exact document and page or row evidence.
4. Verified standard text, with edition and clause evidence.
5. Assistant output or inferred interpretation: candidate only, never gold by itself.

## Case statuses

- `UNREVIEWED`: extracted candidate, no human decision.
- `NEEDS_CONTEXT`: correction exists but target row or scope is ambiguous.
- `ADJUDICATED`: input, decision, scope and expected output are traceable.
- `REJECTED`: duplicate, irrelevant or invalid cable-list case.

Only `ADJUDICATED` cases enter scored golden evaluation. Baseline characterization tests remain separate.

## Current adjudicated case

- `GOLD-IMG-20261128-001`: 17 source rows, 10 canonical output rows, user-confirmed voltage/profile and 100m roll conversion. Public fixture uses anonymized equipment labels. The decision applies only to this image case, not as a global rule.

## Executable integrity gate

`v30core.validation.golden_dataset_audit` validates source hashes and manifest linkage, adjudication status and decision evidence, unique source row IDs, canonical model/unit aggregation keys and Decimal output totals. The audit runs as a mandatory V30.1 release check. Manifest source IDs must be unique; one source image has one current adjudication record, with its history represented in version control rather than duplicate conflicting rows.

## Required invariants

- Preserve exact raw input and source message IDs or upload reference.
- Every changed field has a decision evidence reference.
- Do not infer missing model, voltage, unit, quantity, colour, project or scope.
- Unit conversions state their basis and use Decimal.
- Keep user corrections separate from assistant proposals and outputs.
- Do not merge batches unless explicitly requested.
- Split by conversation/batch, not randomly by individual rows.
- Never commit raw private chat exports or customer-identifying source text to this public repository.

## Directories

- `schema/`: canonical case contract.
- `cases/adjudicated/`: reviewed expected outcomes.
- `cases/unreviewed/`: candidates awaiting review.
- `sources/manifest.json`: source hashes and coverage.
- `tools/`: deterministic extraction utilities.
- `reports/`: quality and coverage reports.

## PEN / N / PE auxiliary section regression

`regression/auxiliary_section_pen_npe.json` is a six-vector Golden Regression Dataset based on the user's confirmed 0.6/1kV 3+1 / 3+2 / 4+1 table. It covers PASS, undersized BLOCK, oversized WARN, unlisted main section HOLD, missing N/PE role evidence HOLD, and true PEN HOLD. Every vector is executed against both the deterministic Decimal validator and the independent validator. The dataset's source is the user's provided engineering table; it is not claimed as verbatim national-standard text.

## Four-core twisted-pair regression

`regression/twisted_pair_4core.json` is the golden regression dataset for the two independent rules `CABLE-TWISTED-4CORE-MODEL-001` and `CABLE-TWISTED-4CORE-QUANTITY-002`. It covers RYS, RYJS and RVS 4-core inputs plus a 2-core no-op control. Expected model notation is `2×S`; expected quantity factor is 2 only for the 4-core source. Nested `2×2×S` is forbidden.


## Quantity breakdown evidence regression

`regression/quantity_evidence.json` is the Golden Regression Dataset for source quantity calculation evidence. It includes `36+28=64` PASS, exact Decimal component addition, a component-sum mismatch and a source-quantity mismatch. Runtime integrity is checked by `golden_dataset_audit`; actual validator behavior is tested by `test_quantity_evidence_audit.py` and the mandatory pipeline release-gate tests. Evidence schema: `components`, `operator=sum`, `stated_total`, optional `unit`, `source_type`, and `source_ref`. When `quantity_evidence_required=true`, missing evidence is HOLD. Both deterministic and independent validators must pass.
