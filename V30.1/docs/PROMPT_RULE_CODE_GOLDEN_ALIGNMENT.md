# Prompt–Rule Registry–Code–Golden Alignment

## Purpose

This phase closes the governance gap between accumulated user-confirmed rules, the canonical machine-readable registry, deterministic validators, independent checks and adjudicated evaluation data.

It is a consistency and release-integrity layer. It does not prove that every historical prompt instruction has already been migrated, nor that the current golden corpus is statistically representative.

## Canonical registry

File: `v30core/rules/registry.json`

- Registry: `V30.1-CANONICAL`, version `1.0.0`.
- 37 active rules currently registered:
  - 32 voltage profiles declared by `voltage_matrix.PRODUCT_RULES`.
  - 5 user-confirmed WDZ prefix rules declared by `rule_coverage.PREFIX_RULES`.
- Each rule has a stable ID, provenance, scope, severity, condition, constraint, source reference, test references and runtime implementation mapping.
- The archived beta2 rulebook is intentionally not mass-wrapped or silently relabelled. Legacy migration remains section-by-section work.

## Runtime alignment gate

Module: `v30core.validation.runtime_alignment`

The release pipeline now checks:

1. Every runtime voltage/prefix rule ID exists in the canonical registry.
2. Every active registry rule is actually declared by a runtime validator; orphan active rules block.
3. Every runtime rule is active.
4. The registry has no structural conflicts.
5. Every active runtime rule has test references.
6. Every test reference resolves to an actual Python test method in the V30.1 test tree.

Failure codes include `RUNTIME_RULE_NOT_REGISTERED`, `ACTIVE_REGISTRY_RULE_NOT_EXECUTED`, `RUNTIME_RULE_NOT_ACTIVE`, `RULE_REGISTRY_CONFLICT`, `RULE_TEST_MAPPING_MISSING` and `RULE_TEST_REFERENCE_UNRESOLVED`.

## Golden corpus integrity gate

Module: `v30core.validation.golden_dataset_audit`

The audit checks:

- unique source IDs in `datasets/golden/sources/manifest.json`;
- adjudicated-case source filename/hash linkage to the manifest;
- adjudication status, authority and decision message reference;
- unique source-row identifiers;
- unique canonical model/unit output keys;
- exact Decimal totals by unit;
- consistency between manifest adjudication state and the case fixture.

The duplicate image manifest records for `SRC-IMG-20261128-001` were reconciled to one current adjudicated record. The case remains one case, with 17 input rows, 10 expected output rows and 11,038m total.

## Release integration

`v30core.pipeline` runs both audits as mandatory release validators. If either registry alignment or golden integrity fails, the iterative loop records a blocking finding and suppresses `tsv5`.

Regression tests patch each audit to a failing state and prove that no release TSV is emitted.

## CI evidence

Latest verified workflow: 54 unit tests and 29 regression tests passed.

## Explicit limitations / remaining work

- 37 registered rules cover only the current production voltage and WDZ-prefix validator surfaces. They are not a complete migration of every rule accumulated in prompts, user corrections, beta2 Rulebook, standards and project workflows.
- Registry test references are checked for existence, but tests are not yet individually linked to machine-readable positive/negative/adversarial categories or mutation coverage.
- The golden integrity audit validates corpus metadata and arithmetic consistency; it does not yet run the deterministic pipeline against every adjudicated fixture and compare the serialized output row-for-row.
- Only one adjudicated golden case exists. The 158 lexical candidates and 38 high-priority correction candidates remain unreviewed and must not be scored as gold.
- No held-out test split or reliable generalization/accuracy estimate exists yet.

## Next implementation sequence

1. Add a golden execution adapter and compare actual pipeline output with adjudicated expected rows without relaxing project-scope boundaries.
2. Add explicit positive, negative, boundary and adversarial test classes to each registry rule.
3. Migrate remaining global rules from the user-confirmed prompt/rule sources into registry records with provenance and code mappings.
4. Add mutation testing for the release validators.
5. Only after enough diverse adjudicated batches exist, create a held-out evaluation split.

## PEN / N / PE rule migration (2026-11-29)

The mandatory prompt module `prompts/V30.1_MASTER_PROMPT_PEN_N_PE.md` has been added. Canonical Registry now includes `CABLE-AUX-SECTION-TABLE-001` and `CABLE-PEN-IDENTITY-001`. The Decimal deterministic validator and separately implemented independent validator are integrated into the iterative release pipeline. Six Golden Regression vectors cover PASS/BLOCK/WARN/HOLD. Runtime alignment now covers 39 rules and 51 test references. BLOCK/HOLD suppress TSV-5; WARN is retained in the validation report without automatic model correction. True PEN remains HOLD until its dedicated current-standard and design criteria are configured; the user's N/PE auxiliary table is not used to certify PEN.


## User-confirmed YJY prefix completion and product mappings (2026-12-01)

- The YJY power-cable family receives a WDZ prefix when the source omits the low-smoke halogen-free prefix, while preserving the source fire grade: bare `YJY` → `WDZ-YJY`; `N-YJY` → `WDZN-YJY`; `ZA-YJY` → `WDZA-YJY`; `ZAN-YJY` → `WDZAN-YJY`; `ZB-YJY` → `WDZB-YJY`; `ZC-YJY` → `WDZC-YJY`.
- User-confirmed product-code corrections: `YJRV` → `YJVR`; `YJ(F)E` → `WDZ-YJ(F)Y`; `YJFER` → `YJ(F)YR`; `YJY22` → `YJY23` followed by the applicable WDZ-prefix completion.
- Existing `N-NH` → `N-` preprocessing remains in place. `N-YJLV` is a valid user-confirmed product family and must not be blocked solely for its aluminium conductor.
- Every transformation is model-only; it must not alter quantity, unit, source order or row lineage. The YJY prefix policy is registered, independently checked by source-row lineage and covered by positive/negative regression cases.
