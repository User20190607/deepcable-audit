# V30.1 Deep Parsing — Test Specification (M1–M3)

- Status: **FROZEN CONTRACT**
- Test plan version: 1.0.0
- Primary full-corpus characterization target: `V30.1_采购清单_专家分工复核版.xlsx`, worksheet `原始清单_标准化` (2,989 data rows; verified in Library copy). - Scored gold: only ADJUDICATED cases in repository Golden Dataset v0.2.

## 1. Test layers

1. Unit tests: lexical tokenization, offset mapping, segmentation, family matching.
2. Contract tests: schema, serialization, null/empty distinction, deterministic output.
3. Golden regression: run every row from the existing Golden Dataset without mutation.
4. Differential report: compare M1–M3 parse outputs against baseline parser observations; differences are reviewed, not automatically treated as defects.
5. Safety tests: prove no normalization/mapping/voltage inference side effects.
6. Integration guard: prove current V30.1 pipeline and TSV-5 behavior remain unchanged.

## 2. Golden Dataset preflight

Before test execution:
- Read the authoritative Golden Dataset README/manifest and enumerate all source files.
- Verify the repository's scored Golden Dataset v0.2 independently. At design freeze, its manifest identifies one adjudicated image case with 17 source rows; only ADJUDICATED cases are scored.
- Use the located Library workbook `V30.1_采购清单_专家分工复核版.xlsx`, sheet `原始清单_标准化`; it contains 2,989 data rows and 12 columns (2,990 physical rows including header).
- Recompute SHA-256 at execution time and compare with the design-time observed hash `02e3b6da57f0ca1ae27881e02674e51719e58724a4e0f230baaf57710f0ae920`. A mismatch requires recording a new source version and review; never overwrite the prior manifest.
- Preserve source row order and stable row identity using the source's purchase-plan number plus sequence; do not use material code alone because the prior report identified a duplicate material code.
- Keep the raw procurement workbook out of the public GitHub repository. Use local/connected-file execution and commit only anonymized fixtures and derived, non-sensitive reports.
- Do not call the 2,989 historical rows adjudicated gold. Use them for full-corpus parser characterization/regression. Score accuracy only on ADJUDICATED cases in Golden Dataset v0.2.
- Record dataset version, source file list, SHA-256 for every source file, row count, unique row IDs and source ordering.
- Preserve the original files read-only.
- Ensure all 2,989 source rows are represented exactly once in parser output.
- Record missing, duplicate and unparseable row IDs separately.

A successful preflight is required before any full-corpus result is reported. Full-corpus parser characterization and adjudicated golden scoring must be reported separately.

## 3. Required unit cases

### M1 lexical analysis
- ×, x, X and * multiplication symbols are recognized as lexical variants without modifying raw text.
- Parentheses in `YJ(F)Y` are retained.
- Hyphens in product codes and armor forms are retained.
- Slash in `0.6/1kV`, `8.7/15kV`, and `26/35kV` is retained.
- Multiple spaces, tabs and full-width whitespace preserve source offsets.
- Unknown punctuation and tokens are retained and diagnosed.
- Offset map round-trips every normalized token to exact original span.

### M2 field segmentation
- Model, voltage and conductor expression are separated where unambiguous.
- Separate source columns are preserved distinctly from a combined raw model-spec field.
- Examples include `4×25+1×16`, `3*70+2*35`, `1×400`, and control cable core counts.
- Installation text and descriptive residue are not discarded.
- Missing voltage remains missing; malformed voltage remains a diagnostic; no default is inserted.
- Competing parses return AMBIGUOUS with candidate spans.

### M3 family recognition
- Power, control, building-wire, flexible, twisted-pair/signal, medium/high-voltage and special/unknown routes are covered.
- Longest valid product token wins only where registry precedence explicitly defines it.
- `KYJV`/control family must not be misrouted to power family because of shared suffixes.
- `YJ(F)Y` is retained as a distinct product token candidate.
- `YJVR` is not silently rewritten to `YJRV` or another family.
- Armor suffixes 22/23/32/33/62/63/72/73 remain part of candidate token evidence; no structural correction is performed in M3.
- Unknown product code returns UNKNOWN with source span and retained token.

## 4. Golden regression outputs

For each row, persist:
- source row ID and source index
- raw model-spec fields
- M1 token stream
- M2 segment result and candidate alternatives
- M3 family result and registry version
- parser status and diagnostics
- deterministic canonical output hash

Aggregate report must include:
- total source rows
- total parsed outputs
- missing/duplicate rows
- PARSED/PARTIAL/AMBIGUOUS/INVALID_INPUT/ERROR counts
- family distribution
- unknown token frequency
- ambiguous segmentation cases
- family recognition changes relative to baseline
- examples for every diagnostic code
- runtime version and wall-clock time (performance is descriptive, not an acceptance claim).

## 5. Safety invariants (zero tolerance)

- Raw source fields changed: 0.
- Source rows dropped: 0.
- Duplicate or merged row identities: 0.
- Parser-generated target model mappings: 0.
- Parser-generated prefix completions: 0.
- Parser-generated voltage defaults/corrections: 0.
- Product material, fire grade, shield or armor inferred as validated fact: 0.
- Calls to project mapping or legacy rewrite functions: 0.
- Changes to active rulebook and current production output: 0.

Any violation fails the phase.

## 6. Determinism and coverage

- Repeated run over same inputs and same registry must produce identical canonical JSON hashes.
- Unit test coverage must include every active token kind, family enum and diagnostic code.
- Parser characterization coverage must be 100% of the verified 2,989-row corpus once located. Scored golden coverage must be 100% of ADJUDICATED rows in v0.2, not unreviewed candidates.
- Every ambiguous/unknown family result must remain traceable to the original row and source span.
- No accuracy percentage is reported for the 2,989-row corpus until a human-adjudicated expected-label subset exists. Recognition distribution and agreement with historical assistant output are not accuracy. Only the repository's ADJUDICATED cases may be used for scored golden metrics.

## 7. Phase acceptance

M1–M3 can be considered implemented only when:
1. Unit and contract tests pass.
2. Golden preflight reconciles the 2,989 row count.
3. Every source row has exactly one output.
4. All zero-tolerance safety invariants pass.
5. Existing V30.1 tests pass unchanged.
6. Differential findings are reviewed and documented.
7. A reviewer approves a separate integration PR. No direct merge to `v30.1` by this implementation phase.
