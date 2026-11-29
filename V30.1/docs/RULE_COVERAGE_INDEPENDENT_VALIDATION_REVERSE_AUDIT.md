# V30.1 Rule Coverage, Independent Validator and Reverse Audit

## Incident

The first known failure case is the RYY prefix omission: source `RYY...` was emitted as `RYY...` rather than the user-required `WDZ-RYY...`. The earlier response claimed multiple review loops, but there was no executable independent check proving that every applicable product-family rule had run. This incident is recorded as a regression, not described as a successful historical validation.

## Three release gates

1. **Rule Coverage Matrix** — derives the product families present in the source batch and requires an explicit check for every governed family. Current user-confirmed prefix matrix: RYY, RYS, RYSP, RYYP, RYYSP → WDZ-.
2. **Independent Validator** — checks serialized output using a separate implementation that does not import the production cable parser/normalizer. It also checks the explicit RYSP/RYYSP pair notation `1×2×截面`.
3. **Reverse Audit** — requires every source row to map to exactly one output row, checks aggregate quantities with Decimal against linked source rows, and rejects missing, duplicate or unknown lineage references.

All three gates are separate. A quantity/lineage pass does not imply a model-rule pass.

## Regression case REG-PREFIX-001

- Input contains RYY, RYS, RYSP, RYYP and RYYSP.
- The known-bad historical output leaves RYY without WDZ-. The Rule Coverage Matrix and Independent Validator must reject it.
- The corrected output adds WDZ- to all five families. All three gates must pass.
- RYSP and RYYSP must use `1×2×截面`; the independent structural validator rejects `2×截面` for those families.

## Scope

The five-family prefix mapping is based on the user's explicit instruction in this workflow. It is stored as a governed V30.1 policy fixture and should not be generalized beyond the approved rule scope without a separate rulebook decision.

## Limitations

- This commit adds executable validation utilities and regression tests. It does not yet wire the three gates into every production TSV release path; that integration remains a required follow-up.
- The independent validator is separate code, but still runs in the same CI trust boundary. Stronger independence could use a separately maintained rule fixture or a second implementation language in a later hardening stage.
- Voltage defaults and other product-family transformations are not inferred by this prefix matrix; they remain governed by their own reviewed rules.

## Running tests

```bash
PYTHONPATH=V30.1 python -m unittest V30.1/tests/regression/test_rule_coverage_reverse_audit.py -v
```

## PEN / N / PE unequal-core cable coverage (2026-11-29)

- Added active Registry IDs `CABLE-AUX-SECTION-TABLE-001` and `CABLE-PEN-IDENTITY-001`.
- Runtime alignment includes the new `PEN_RULES` IDs; current total is 39 active runtime rules with 51 executable test references.
- The deterministic validator uses Decimal and checks the user-confirmed 3+1 / 3+2 / 4+1 section table. Each auxiliary conductor is compared independently.
- The independent validator has its own parser and duplicated reference table; it does not call the deterministic validator.
- Six golden regression vectors cover PASS, undersized BLOCK, oversized WARN, unmapped main section HOLD, unknown N/PE roles HOLD and true PEN HOLD.
- Pipeline runs both validators. BLOCK/HOLD prevent TSV-5 release; WARN remains visible in the audit output and does not rewrite the model.
- True PEN is not certified by the N/PE auxiliary table. It remains HOLD until a separate evidence-backed PEN criteria module is verified.
- The rule table is user-confirmed engineering guidance and is not represented as verbatim national-standard text.

## Four-core twisted-pair rules (2026-11-29)

Two separate active rules are registered: `CABLE-TWISTED-4CORE-MODEL-001` (4×S → 2×S model expression for RVS/RYJS/RYS) and `CABLE-TWISTED-4CORE-QUANTITY-002` (Decimal quantity ×2 for the same source row, after existing unit/pack conversion). They have separate deterministic runtime modules, an independent validator, four Golden Regression vectors and release-gate integration. Runtime alignment is expected to cover 41 rules and 55 test references. The independent validator rejects `2×2×S`, wrong quantity factors and broken source-row links.
