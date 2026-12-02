# HERD v1.0 — Historical Error Regression Dataset

## Purpose

HERD is a dedicated, continuously maintained regression corpus for real failures previously observed in V30.1 cable-list processing. Its goal is to prevent recurrence of known errors. It is independent from, and complementary to, the adjudicated Golden Dataset.

- **Golden Dataset:** measures correctness against evidence-backed, user-adjudicated expected outputs.
- **HERD:** replays known failure patterns and verifies that previously corrected defects do not recur.

A case enters the adjudicated suite only when its expected behavior is supported by an explicit user decision, a traceable approved rule, or authoritative product-standard evidence. Historical assistant output alone is never an oracle.

## Directory layout

- `schema/case.schema.json`: case contract.
- `cases/adjudicated/`: confirmed expected behavior; executed as blocking regression tests.
- `cases/defect_observations/`: reproducible legacy defects; expected legacy behavior is recorded only to characterize the old implementation, never to bless it.
- `cases/pending_review/`: useful historical candidates that lack a complete oracle or exact scope; non-blocking and excluded from accuracy scoring.
- `manifest.json`: counts, dataset version, admission rules and links to existing regression suites.

## Case lifecycle

`CAPTURED → EVIDENCE_REVIEW → ADJUDICATED → REGRESSION_ENABLED`

Alternative outcomes: `PENDING_REVIEW`, `REJECTED_DUPLICATE`, `SUPERSEDED`.

Every case must preserve:
1. exact raw input (including punctuation and original spelling);
2. expected behavior or a clearly marked unresolved question;
3. the error category and a concise failure explanation;
4. evidence type, source reference, authorization scope and reviewer decision;
5. whether it is blocking, characterization-only, or pending.

## Evidence and scope rules

Evidence priority:
1. explicit user correction/authorization tied to a rule or source row;
2. user-approved final output for the same batch;
3. contract, drawing or technical agreement;
4. applicable standard text with edition and clause;
5. manufacturer technical documentation, within its stated product scope;
6. assistant output or inferred interpretation — candidate only.

Do not widen a project-specific authorization into a global standard rule. Do not turn a product-standard parsing fact into permission to perform a model mapping. A mapping case must record both the target and its authorized scope.

## Privacy

Do not commit customer-identifying source workbooks, raw customer procurement descriptions, account details, or private chat exports. Store only minimal model strings and quantities needed for the test, after review for sensitive identifiers. Source workbooks remain in the user's Library. Public fixtures must be anonymized.

## Execution policy

- All `ADJUDICATED` cases are blocking regression tests.
- `DEFECT_OBSERVATION` cases verify that a legacy defect can be reproduced in a pinned historical snapshot; a reproduced defect is not a pass condition for current V30.1.
- `PENDING_REVIEW` cases are not used as correctness oracles and must not cause automatic normalization.
- Any production bug fix must add or update a HERD case in the same change.
- HERD must run alongside unit tests and Golden Dataset checks before a release candidate is approved.

## v1.0 initial coverage

The initial adjudicated cases cover:
- numeric armor / sheath suffixes as structural tokens;
- YJY22/YJY23 project authorization boundaries;
- WDZ prefix completion and de-duplication;
- N-series prefix handling and duplicate-prefix cleanup;
- YJ(F)E and YJFER distinct mappings;
- YJRV → YJVR and N-YJLV preservation;
- ZAN-YJY23 prefix completion;
- R-family source-prefix conditions;
- explicitly authorized control-cable mapping families and structure gates.

The first release is a curated seed, not a claim that every historical error has already been extracted. Additional cases are to be imported from historical conversations, adjudication workbooks and existing regression files only after evidence review.
