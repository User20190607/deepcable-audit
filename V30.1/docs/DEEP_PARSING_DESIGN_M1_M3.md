# V30.1 Deep Model Parsing — Frozen Design (M1–M3)

- Status: **FROZEN DESIGN / IMPLEMENTATION NOT STARTED**
- Design version: 1.0.0
- Target baseline: `v30.1`
- Development branch: `feat/v30.1-deep-parser-design-m1-m3`
- Scope: M1 Lexical Analyzer, M2 Field Segmenter, M3 Product Family Recognition
- Test corpus: the verified 2,989-row historical workbook `V30.1_采购清单_专家分工复核版.xlsx`, worksheet `原始清单_标准化`, used as a full-corpus characterization/regression input. The repository's scored Golden Dataset v0.2 remains a separate adjudicated corpus.

## 1. Decisions frozen by the user

1. Use deep structural parsing as the long-term model representation.
2. Preserve every source field and the exact raw model text. Never overwrite source data.
3. Produce parsed/normalized fields independently from source fields.
4. First implementation scope is M1–M3 only.
5. Regression strategy is the 2,989-row historical Golden Dataset.
6. Freeze design, data model, interface contract and test specification before implementation.
7. Work on a feature branch. Do not commit implementation or design changes directly to `v30.1`.
8. Parsing is not normalization. M1–M3 must not apply product mappings, prefix completion, voltage defaults, material substitutions, armor rewrites, or other model corrections.

## 2. Baseline observations

The current V30.1 runtime is entered through `v30core/pipeline.py` and imports the compatibility implementation in `v30core/compat/beta2_engine_snapshot.py`. The existing `ModelAST` is a shallow dataclass containing original text, prefix, product, grade, voltage, conductor components, category, unknown tokens and armor. The canonical rule registry and independent validators already exist.

The new parser must be introduced alongside the existing runtime and integrated only after parity and regression acceptance. It must not silently replace the compatibility parser in this phase.

The 2,989-row source workbook was located in the user's Library and independently inspected: `V30.1_采购清单_专家分工复核版.xlsx`, worksheet `原始清单_标准化`, 2,989 data rows (2,990 physical worksheet rows including header), 12 columns. Its SHA-256 in the inspected working copy is `02e3b6da57f0ca1ae27881e02674e51719e58724a4e0f230baaf57710f0ae920`. The repository's `datasets/golden/README.md` and `sources/manifest.json` describe a separate Golden Dataset v0.2; its manifest currently identifies one adjudicated image case with 17 source rows, and only ADJUDICATED cases enter scored golden evaluation. Therefore, use the 2,989-row workbook for full-corpus characterization/regression, and use only adjudicated v0.2 cases for scored golden metrics. Never commit the raw customer/procurement workbook to the public repository; keep only an approved anonymized fixture, source hash, counts and derived aggregate reports.

## 3. Scope and non-goals

### In scope

- M1: lossless lexical normalization view and tokenization, with source offsets.
- M2: segmentation into model token, voltage token, conductor expression, and residual description/installation tokens.
- M3: conservative product-family recognition and parser routing labels.
- Typed, versioned data contracts and structured diagnostics.
- Unit tests, golden regression harness, coverage and traceability reports.
- Unknown token retention; ambiguity reporting; deterministic behavior.

### Explicitly out of scope

- Deep decomposition of insulation, sheath, shielding, armor and outer-sheath semantics (future M4).
- Model normalization or product-code mapping.
- Prefix completion, prefix rewriting, fire-grade inference.
- Voltage inference/defaulting or voltage correction.
- Conductor-size correction, auxiliary-core sizing, quantity conversion, aggregation, sorting, TSV/Excel publishing.
- Automatic standard compliance claims.
- AI-driven mutation of parsed values.
- Changing active canonical rule registry entries or existing authorizations.

## 4. Architecture and data flow

`SourceRow` (immutable) → M1 `LexicalDocument` → M2 `SegmentedModel` → M3 `FamilyRecognition` → `ParseEnvelope` (status + diagnostics + provenance).

M1–M3 are pure deterministic transformations. They do not access the network, external model services, mutable global state, or project-specific mapping presets. Any future AI-assisted adjudication must be a separate, explicit proposal interface and cannot mutate parser output.

### M1 — Lexical Analyzer

- Preserve original string byte-for-byte/code-point-for-code-point in `raw_text`.
- Build a separate normalized view for recognition; never write it back to source.
- Normalize only safe lexical equivalents in the recognition view: supported multiplication glyph variants (×, x, X, *), whitespace classes, and known separator variants.
- Preserve a reversible offset map from normalized spans to original source spans.
- Tokenize with token kind, raw lexeme, normalized lexeme, start/end offsets and confidence (deterministic confidence is either exact or uncertain; do not use probabilistic scores).
- Never delete unknown characters or tokens. Emit diagnostics instead.
- Do not conflate punctuation that may be semantically meaningful in product codes (for example parentheses in YJ(F)Y, hyphens in screen/armor structures, slash in voltage notation).

### M2 — Field Segmenter

- Segment the recognition view into candidate fields: model token, voltage token, conductor expression, installation/mounting expression, descriptive residue.
- Use anchored grammars and token boundaries, not unconstrained substring replacement.
- Preserve exact source spans and original lexemes for every segment.
- Support conductor expressions such as `4×25+1×16`, `3*70+2*35`, and one-core `1×400` as opaque M2 segments. Detailed electrical validation belongs to later stages.
- If two segmentations are plausible, return `AMBIGUOUS` with candidates; do not choose by guess.
- If a voltage-like token is absent or malformed, report it as absent/invalid; do not supply a default.
- Residual text is retained and classified as unassigned; never discard it.

### M3 — Product Family Recognition

- Recognize family using the longest valid product-code candidate and an explicit, versioned family registry.
- Product family is a routing classification, not a claim that the product is compliant or standard-valid.
- Initial routing families: power cable, control cable, building wire, flexible cable, twisted-pair/signal cable, medium/high-voltage cable, special/unknown.
- Recognition must distinguish the control prefix `K` and preserve product token evidence; do not strip prefixes to force a match.
- Armor/screen suffixes and voltage are not to be interpreted semantically in M3 beyond retaining the token sequence and family-specific candidate match.
- Unknown or competing candidates return `UNKNOWN` or `AMBIGUOUS`, with all candidates and token spans.

## 5. Core invariants

1. Source immutability: `source.raw_model_spec == parsed.raw_model_spec`.
2. Losslessness: every input character belongs to a token/segment or is covered by an explicit unclassified-span diagnostic.
3. Determinism: identical input + same parser/registry version yields byte-identical serialized output.
4. No silent repair: lexical normalization is a parallel view, not a correction to the source.
5. No inference: no prefix, voltage, product code, material, armor, conductor or family may be invented.
6. Unknown preservation: unknown tokens remain in output and force review status when they affect classification.
7. Family confidence is categorical: `RECOGNIZED`, `AMBIGUOUS`, `UNKNOWN`; never present as a percentage.
8. Stable row lineage: every parsed result points to exactly one source row.
9. No mapping side effects: M1–M3 must not call `resolve_project_mappings` or the legacy preprocessing rewrite path.
10. Backward compatibility: the existing V30.1 pipeline remains the release path until a later approved integration decision.

## 6. Result statuses

- `PARSED`: required M1–M3 fields segmented and family recognized without unresolved ambiguity.
- `PARTIAL`: some fields segmented but family or one or more fields are unknown.
- `AMBIGUOUS`: multiple plausible segmentations or family candidates.
- `INVALID_INPUT`: empty or structurally unusable input.
- `ERROR`: unexpected parser failure; include stable error code, never silently drop row.

These are parser statuses only. They do not replace V30.1 validation statuses PASS/WARN/HOLD/BLOCK.

## 7. Integration boundary

A future adapter may feed the M3 output to M4 deep parser. A separate normalizer may consume approved AST plus authorization registry. Until that later phase is designed and tested, this phase must not alter pipeline release output, TSV-5, mapping decisions, rule registry, or production behavior.

## 8. Acceptance gates

- All design contracts and schema examples reviewed.
- Unit tests pass for M1–M3.
- The 2,989-row workbook is separately hashed and counted; the v0.2 adjudicated golden corpus is audited according to its own manifest.
- 100% row lineage and raw text preservation.
- No row silently dropped.
- No parser-generated model mapping or voltage default.
- Every unrecognized/ambiguous case retained with diagnostic and source row ID.
- Existing baseline tests continue to pass unchanged.
- Before any integration, publish baseline-vs-new parse comparison with exact counts and sampled diffs; no accuracy claim without adjudicated expected labels.

## 9. Change control

Any change to this frozen design requires:
1. A documented design change request.
2. Impact analysis on data model, interfaces, Golden Dataset and downstream consumers.
3. Explicit review before implementation.
4. Version increment and updated test cases.

This document freezes the design boundary, not the correctness of future code or any product-standard interpretation.
