# V30.1 Baseline Inventory and V30.1 ↔ V31 Dual-Run Plan

- Document ID: V31-EVAL-BASELINE-001
- Version: 0.1.0
- Status: FROZEN BASELINE INVENTORY (initial; evidence gaps remain)
- Baseline branch: v30.1
- Baseline commit: 9feeca6998c8064ccac451a7362d025b01bfb095
- Baseline workflow: .github/workflows/v30.1-regression.yml
- Runtime in CI: Python 3.11

This document distinguishes executable fixtures, adjudicated Golden data, defect-characterization cases and unreviewed historical candidates. They are not interchangeable.

---

## 1. Pinned V30.1 baseline

The V30.1 branch currently points to:

9feeca6998c8064ccac451a7362d025b01bfb095

The checked-in workflow compiles V30.1 and runs:
1. Unit tests from V30.1/tests/unit.
2. Regression tests from V30.1/tests/regression.

The baseline must be pinned to this commit for the first parity run. If V30.1 changes later, a new baseline record must be created rather than silently moving the reference commit.

V30.1 remains the control implementation. V31 must not replace the V30.1 entrypoint during development.

## 2. Existing evidence inventory

### 2.1 Adjudicated Golden corpus

The repository documents one adjudicated image-backed Golden case:

- Case: GOLD-IMG-20261128-001
- Source rows: 17
- Expected canonical output rows: 10
- Expected total: 11,038m
- Scope: that specific image case
- Public fixture: anonymized equipment labels
- Adjudication: user-confirmed

The adjudication includes image-scoped ZC-YJV voltage completion, the BVR profile and the 100m-per-roll conversion. These case-specific voltage/profile decisions must not be promoted to universal defaults without separate rule evidence.

This is the only currently documented adjudicated full-batch Golden case in the inspected V30.1 corpus. It is not a statistically representative accuracy benchmark.

### 2.2 Existing real-batch end-to-end test fixtures

The following V30.1 unit tests execute the full pipeline on historical/user-provided batch transcriptions. They are valuable replay candidates, but must be distinguished from fully adjudicated Golden fixtures:

| Fixture | Source rows | What it exercises | Current treatment |
|---|---:|---|---|
| test_current_handwritten_zc_yjv_batch.py | 10 | Handwritten ZC-YJV quantities, quantity evidence such as 36+28=64 and 52+54+52=158, aggregation and role overrides | Replay candidate; re-check each expected row and original image evidence before scoring as Gold |
| test_current_image_cable_batch_20261130_05.py | 5 | Image transcription, voltage completion, m unit normalization, fractional engineering quantities | Replay candidate; re-adjudicate source transcription and every expected model |
| test_current_image_material_rows.py | 2 | WDZB-YJY / WDZB-RYJY material rows, voltage completion and TSV-5 | Replay candidate; re-adjudicate exact source image and output |

Important: a test that asserts RELEASED proves only that the current code and test expectation agree. It does not by itself prove the expected output is technically correct. Each candidate must be checked against its original image/file and explicit user decision before it enters the scored Golden corpus.

### 2.3 Beta2 known-findings characterization set

V30.1 contains ten named cases in:

V30.1/tests/regression/cases/beta2-known-findings.jsonl

Themes include:
- concatenated prefix parsing
- stale validation state after patch
- quantity conversion basis
- voltage default behavior
- WD prefix / PVC material conflict
- fractional-metre validation
- unit alias normalization
- hundred-metre unit normalization
- roll conversion default
- project mapping authorization

These are historical baseline characterization cases. Their expected_baseline_status records the observed beta2 behavior, including behaviors that are known defects. A passing characterization test may mean that the old defect was reproduced correctly. It must not be counted as a V31 positive accuracy result.

For V31, create separate desired-behavior cases after each oracle is reviewed and approved.

### 2.4 Historical conversation candidates and retrieval gaps

The V30.1 Golden Quality Report and source manifest record:

- September export: 787 message objects (379 user, 408 assistant).
- A prior replay report recorded 793 objects (385 user, 408 assistant). The six-message discrepancy remains unresolved.
- 158 cable-related user messages were extracted by lexical candidate search. They remain unreviewed and are not Gold labels.
- 38 high-priority correction candidates remain unreviewed unless individually adjudicated.
- The October audit source named 2026-10_chat_export.txt (reported 92,365 characters) was not retrieved.
- A separate 2026-10_非群聊.txt exists but has different/unconfirmed scope and must not be substituted.

The historical-source discrepancy must be resolved before claiming complete historical coverage. Missing files must not be recreated from memory or inferred from assistant responses.

### 2.5 Privacy boundary

The repository is public. Do not commit:
- raw customer chat exports
- customer names, project identifiers or contact details
- original private images unless separately approved
- detailed private review workbooks

Use local secure source storage, anonymized row fixtures, hashes and source locators. If source access cannot be reproduced, mark the case NOT_REPLAYABLE rather than inventing data.

---

## 3. Corpus classification and admission policy

Every historical item must be assigned one of these statuses:

| Status | Meaning | Scored as accuracy Gold? |
|---|---|---|
| ADJUDICATED_GOLD | Source, scope, row interpretation and expected output are explicitly reviewed | Yes |
| REPLAY_CANDIDATE | Existing executable fixture with plausible user-confirmed expectation, but evidence review is incomplete | No, until adjudicated |
| DEFECT_CHARACTERIZATION | Reproduces historical implementation behavior, possibly wrong | No |
| UNREVIEWED_CANDIDATE | Extracted from history but no adjudicated expected output | No |
| NEEDS_CONTEXT | Correction exists but target row, scope or authority is ambiguous | No |
| NOT_REPLAYABLE | Source bytes or required context are unavailable | No |
| REJECTED | Duplicate, irrelevant or invalid case | No |

Golden admission requires:
1. Stable case and source IDs.
2. Exact source file hash and source locator.
3. Original source rows or a privacy-safe faithful transcription.
4. Expected canonical output and expected release status.
5. Decision authority and evidence references.
6. Scope declaration (global, project, batch or row).
7. Independent review of model, voltage, structure, unit, quantity, remarks and aggregation.
8. At least one regression test.
9. No unresolved discrepancy that affects the expected result.

Assistant output alone is never an adjudication authority.

---

## 4. Dual-run protocol

### 4.1 Run modes

- Baseline mode: V30.1 at the pinned commit.
- Candidate mode: V31 at an explicitly pinned commit and rule registry hash.
- Shadow mode: both run on the same immutable source snapshot; only V30.1 remains the accepted production output until cutover.

### 4.2 Replay sequence

For each case:
1. Verify source hash and source availability.
2. Verify batch boundary and source row inventory.
3. Load the same source snapshot into V30.1 and V31 adapters.
4. Record versioned rule differences. Do not silently force unlike rule policies to appear equivalent.
5. Run each version in a clean, isolated process.
6. Capture full structured outputs, not only TSV text.
7. Normalize serialization-only differences for comparison without altering semantic fields.
8. Compare source-row interpretation, model, voltage, structure, unit, quantity, remarks, transformation ledger, aggregation, findings, validator coverage and release decision.
9. Compare both outputs to adjudicated expected results.
10. Have unresolved differences reviewed and classified.

### 4.3 Difference classes

Each field-level or row-level difference must be classified as:
- V31_CORRECTS_V30_DEFECT
- V31_REGRESSION
- APPROVED_POLICY_CHANGE
- SOURCE_INTERPRETATION_DISAGREEMENT
- EXPECTED_OUTPUT_AMBIGUOUS
- NON_SEMANTIC_SERIALIZATION_CHANGE
- NOT_COMPARABLE
- NOT_REPLAYABLE

A difference must never be labelled an improvement solely because V31's output differs from V30.1. The adjudicated oracle determines correctness.

### 4.4 Required comparison outputs

Produce:
- batch-level comparison report
- row-level diff report
- field-level accuracy report
- source-row coverage report
- quantity reconciliation report
- transformation audit report
- finding/severity comparison
- release-decision comparison
- unscored/ambiguous case register
- aggregate metrics with corpus size and confidence limitations

### 4.5 Metrics

Report counts and rates with denominators:
- exact model match
- voltage/profile exact match
- core structure and conductor-size match
- unit exact match
- Decimal quantity exact match
- remarks/colour preservation
- source-row coverage and lineage
- transformation correctness
- false release on adjudicated critical cases
- false HOLD on adjudicated valid cases
- required-validator execution coverage
- human intervention rate
- not-comparable and not-replayable counts

Do not publish a single accuracy percentage without field-level denominators, case diversity and a held-out batch-level split.

---

## 5. Acceptance gates before V31 cutover

V31 cannot replace V30.1 unless all conditions hold:

1. All adjudicated critical negative cases are blocked or held as expected.
2. No unauthorized model, quantity, unit, colour, conductor-role or project-scope transformation occurs.
3. Source-to-output reconciliation detects all injected omissions, duplicates and unexplained quantity changes.
4. Every required validator records an execution status.
5. Conditional validators record explicit trigger/skip reasons.
6. Independent checks are not aliases of the primary implementation.
7. No V31 regression exists on adjudicated critical cases, unless explicitly approved as a policy change with evidence.
8. All unit, integration, Golden, adversarial and release-gate tests pass.
9. V31 dual-run reports are reproducible from pinned code, rule hashes and inputs.
10. Rollback to V30.1 is tested.
11. The user approves the final dual-run report and cutover.

A passing CI suite alone is not a cutover approval.

---

## 6. Initial replay order

Recommended order for historical replay:

1. GOLD-IMG-20261128-001 — current adjudicated control case.
2. Handwritten ZC-YJV batch — because it exercises handwritten quantity evidence and the explicit 36+28=64 and 52+54+52=158 checks.
3. Image cable batch 2026-11-30-05 — voltage, unit normalization and fractional engineering quantity.
4. Image material rows — low-complexity model/voltage/TSV-5 behavior.
5. Beta2 defect-characterization cases — first preserve observed behavior, then create separate adjudicated desired-behavior tests.
6. September historical candidates — only after resolving source export discrepancy and reviewing individual candidates.
7. October candidates — only after retrieving the exact audit source and confirming its scope.

The first four items are replay candidates/control fixtures, not all independent Gold cases. They must be reviewed before contributing to scored accuracy metrics.

---

## 7. Immediate Phase 0 actions

1. Freeze the V31 architecture specification and ADR change process.
2. Inventory every V30.1 test, rule registry entry, validator and workflow command.
3. Create a machine-readable baseline manifest with pinned V30.1 commit and test commands.
4. Create a historical case manifest with the statuses defined in Section 3.
5. Resolve or explicitly preserve the September export discrepancy.
6. Retrieve the exact October audit source or record it as unavailable.
7. Re-adjudicate the three existing full-pipeline batch fixtures against original source material.
8. Build the replay adapter contract without modifying V30.1.
9. Only then begin Phase 1 implementation.

## 8. Current status

At document creation:
- V30.1 baseline commit is pinned to 9feeca6998c8064ccac451a7362d025b01bfb095.
- One adjudicated full-batch Golden image case is documented.
- Three further real-batch pipeline fixtures are identified as replay candidates pending source-level re-adjudication.
- Ten beta2 known-findings cases are available for defect characterization.
- September and October historical-source limitations remain open.
- No V31 runtime implementation or dual-run result is claimed.
