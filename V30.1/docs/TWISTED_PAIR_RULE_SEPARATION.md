# V30.1 Four-Core Twisted-Pair Rule Separation

## Why the rules are separate

The previous implementation conflated model notation and quantity arithmetic. This caused the invalid model `2×2×1.5` when a source row was 4-core. V30.1 now treats these as two independent transformations with separate Rule Registry IDs, runtime functions, test coverage and audit evidence.

## Rule 1 — model structure

`CABLE-TWISTED-4CORE-MODEL-001`

- Scope: source family RVS, RYJS or RYS with exactly one `4×S` component.
- Output component: `2×S`.
- Preserve the recognized family, prefix, grade and voltage profile; other mappings remain governed by their own rules.
- Never emit `2×2×S`.
- A source already expressed as `2×S` is unchanged.

Runtime: `v30core.validation.twisted_pair_model_rule.normalize_four_core_twisted_model`.

## Rule 2 — quantity conversion

`CABLE-TWISTED-4CORE-QUANTITY-002`

- Scope: only a row matched by Rule 1.
- Apply after existing unit and package conversion.
- Multiply the row quantity by Decimal 2.
- A source already expressed as `2×S` keeps quantity factor 1.
- Record before/after quantity and factor separately from model notation.

Runtime: `v30core.validation.twisted_pair_quantity_rule.apply_four_core_twisted_quantity`.

## Independent audit

`v30core.validation.twisted_pair_independent_validator.audit_four_core_twisted_pairs_independently` independently checks the raw 4-core source model, the exact normalized `2×S` output expression, the Decimal quantity multiplier and the aggregated source-row linkage. It explicitly rejects nested `2×2×S`.

## Golden regression

`datasets/golden/regression/twisted_pair_4core.json` contains four vectors: RYS 4-core, RYJS 4-core, RVS 4-core and an unchanged RYS 2-core control. The golden test executes the real deterministic pipeline transformation and the independent audit.

## Release behavior

The independent audit is part of the mandatory Iterative Agent Loop release validator. Any model-structure, quantity-factor or lineage mismatch is BLOCK and suppresses TSV-5 release. Registry/runtime alignment includes both rules.

## Confirmed example

Input: `WDZBN-B1-RYS-4×1.5`, 12085.15 m

- Model output: `WDZBN-RYS-B1-300/300V 2×1.5`
- Quantity output: `24170.30 m`
- Never: `WDZBN-RYS-B1-300/300V 2×2×1.5`
