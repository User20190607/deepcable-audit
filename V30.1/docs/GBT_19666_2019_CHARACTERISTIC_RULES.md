# GB/T 19666—2019 Characteristic Rules for V30.1

## Status and authority

This document registers the characteristic designation combinations in GB/T 19666—2019, clauses 5.1.1–5.3 and Tables 1–3. The national standards catalogue lists GB/T 19666—2019 as current. Official catalogue: https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=94C99AEBBAA3DA1AC549915623DC3264

The machine-readable source of truth is `v30core/rules/gbt19666_characteristic_registry.json`.

## Mandatory combination order — 5.1.2

Where multiple combustion characteristics are required, the designation order is:

1. Halogen-free (omitted for halogen-containing products)
2. Low-smoke
3. Low-toxicity
4. Flame-retardant
5. Fire-resistant

This is an ordered standard grammar, not a free permutation system.

## Table 1 tokens

| Code | Meaning |
|---|---|
| Z | Single vertical burning flame retardant |
| ZA / ZB / ZC / ZD | Flame-retardant category A / B / C / D |
| W | Halogen-free |
| D | Low-smoke |
| U | Low-toxicity |
| N | Fire resistance under flame exposure |
| NJ | Fire resistance under flame plus mechanical impact |
| NS | Fire resistance under flame plus mechanical impact and water spray |

The standard notes that Z may be omitted for halogen-containing products. Do not interpret the token list as permission to concatenate tokens arbitrarily.

## Table 2 — flame-retardant series

| Series | Complete designations |
|---|---|
| Halogen-containing | ZA, ZB, ZC, ZD |
| Halogen-free, low-smoke | WDZ, WDZA, WDZB, WDZC, WDZD |
| Halogen-free, low-smoke, low-toxicity | WDUZ, WDUZA, WDUZB, WDUZC, WDUZD |

These are complete Table 2 entries. The table does not establish arbitrary combinations outside this list.

## Table 3 — fire-resistant series

| Series | Flame category | Fire-resistant designations |
|---|---|---|
| Halogen-containing | No additional flame category | N, NJ, NS |
| Halogen-containing | A | ZAN, ZANJ, ZANS |
| Halogen-containing | B | ZBN, ZBNJ, ZBNS |
| Halogen-containing | C | ZCN, ZCNJ, ZCNS |
| Halogen-containing | D | ZDN, ZDNJ, ZDNS |
| Halogen-free, low-smoke | No additional flame category | WDZN, WDZNJ, WDZNS |
| Halogen-free, low-smoke | A | WDZAN, WDZANJ, WDZANS |
| Halogen-free, low-smoke | B | WDZBN, WDZBNJ, WDBZNS (printed in source; see anomaly below) |
| Halogen-free, low-smoke | C | WDZCN, WDZCNJ, WDZCNS |
| Halogen-free, low-smoke | D | WDZDN, WDZDNJ, WDZDNS |
| Halogen-free, low-smoke, low-toxicity | No additional flame category | WDUZN, WDUZNJ, WDUZNS |
| Halogen-free, low-smoke, low-toxicity | A | WDUZAN, WDUZANJ, WDUZANS |
| Halogen-free, low-smoke, low-toxicity | B | WDUZBN, WDUZBNJ, WDUBZNS (printed in source; see anomaly below) |
| Halogen-free, low-smoke, low-toxicity | C | WDUZCN, WDUZCNJ, WDUZCNS |
| Halogen-free, low-smoke, low-toxicity | D | WDUZDN, WDUZDNJ, WDUZDNS |

## Source-text anomalies in Table 3

The accessible text of the published standard prints two B-category NS strings as `WDBZNS` and `WDUBZNS`. Both appear inconsistent with clause 5.1.2 ordering and with the adjacent NJ forms.

Applying the stated order gives the candidates:

- `WDBZNS` → candidate `WDZBNS`
- `WDUBZNS` → candidate `WDUZBNS`

**Governance:** these are rule-order-derived candidates, not verified official errata. V30.1 must preserve the literal source strings in its source transcription, keep the candidates in a separate anomaly record, and HOLD either spelling when encountered as an input pending authoritative clarification. Do not silently rewrite supplier source data or claim an official correction without an official erratum/corrigendum.

## V30.1 validation rules

1. Parse against complete Table 2 / Table 3 combinations, not arbitrary token permutations.
2. Keep flame-retardant and fire-resistance registries separate.
3. Apply the 5.1.2 ordering rule.
4. A recognized code is not proof of test compliance or certification.
5. Recognition does not authorize product-family mapping or prefix insertion.
6. Preserve raw source model; generate normalized model separately.
7. The two Table 3 B-category NS anomalies are HOLD pending official clarification.

## Boundary with GB 31247

B1/B2 are not GB/T 19666 codes. They belong to GB 31247 and must remain in a separate registry. Any combined designation across standards requires a separate evidence-backed rule applicable to the product and certification context. This GB/T 19666 registry does not generate B1/B2 combinations.

## Implementation status

This change adds a standard-backed registry, documentation and regression checks. It does not alter production normalization/mapping code. Runtime activation must follow separate implementation and Golden/HERD regression review.
