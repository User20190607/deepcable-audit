# V30.1 Voltage Completeness Matrix

Version: V30.1-VOLTAGE-2.0

## Rule sources and precedence

This matrix is a code transcription of the repository's existing voltage rules, not a newly invented standard catalogue.

1. `references/voltage.md` is the high-priority voltage lock table. Its explicit product-specific locks override generic family inference.
2. V29.1 prompt M4 supplies the general family defaults and threshold rules where the lock table does not give a more specific rule.
3. `archive/V30/beta2/rulebook/rulebook.json` supplies migrated V30 profiles (including global provenance/scope) where consistent with the higher-priority rules above.
4. Explicit source voltage is retained and compared with the applicable family rule. A conflict is HOLD; do not silently replace source data.
5. An exact project override is accepted only when source model, target model, voltage, scope and non-empty authorization_ref all match.
6. Unknown product, ambiguous section, missing evidence or conflicting sources are HOLD. No neighboring-family inference.

## Locked product profiles

| Product family | Default / lock | Conditions |
|---|---|---|
| RVV, RYJY, RYY, JHS | 300/500V | All listed sizes; RYY and RYJY remain distinct product identities. |
| RVVP, RVSP, RYYP, RYJYP, RYJSP | 300/300V | All listed sizes; preserve screen/twist structure. |
| RVS, N-RVS, RYJS, RYS, RYSP, RVVSP, RYYSP | 300/300V | All listed sizes; preserve product identity. |
| RV | <1.5mm²: 300/500V; ≥1.5mm²: 450/750V | The lock table uses strict <1.5 boundary. |
| BV, BYJ | ≤1.0mm²: 300/500V; ≥1.5mm²: 450/750V | 1.0–1.5 interval is undefined and must HOLD. |
| BVR, BYJR | 450/750V | All sizes; this specific lock overrides generic threshold interpretation. |
| BYR, BYJS, RYJ | ≤1.0mm²: 300/500V; ≥1.5mm²: 450/750V | From V29.1 M4 / migrated V30 profiles; undefined interval HOLD. |
| BVV, BLVV | 300/500V | All sizes. |
| KVV, KVVR, KVVP, KVVRP, KYJY, KYJYP, KYY, KYYP | 450/750V | Control cable family. |
| DJYPV, DJYYP, DJYVP and related listed computer cables | 300/500V | As listed in the high-priority voltage reference. |
| PV1-F | DC1500V | Exact series profile in the voltage reference. |
| YJV, YJY, VV, YY, YJLV, YJLY | 0.6/1kV | Low-voltage power cable, conductor section ≥1.5mm². Small-section YJY (<1.5mm²) is HOLD; do not force 0.6/1kV. |
| Medium-voltage YJV/YJV22 etc. | Preserve explicit source rating | 6kV and above must not be rewritten to 0.6/1kV. Missing rating/evidence is HOLD. |
| Mineral families BTTZ, BTTRZ, BBTRZ, YTTWY, NG-A | 0.6/1kV | Apply to the recognized low-voltage mineral families only. |
| CAT6, CAT5E, coax, optical fiber | No power-cable voltage insertion | Data/weak-current products. |

## Validator behavior

- `VOLTAGE_MISSING`: known family has a default but serialized output omits voltage.
- `VOLTAGE_MISMATCH`: output voltage differs from the applicable locked profile.
- `VOLTAGE_SOURCE_RULE_CONFLICT`: explicit source voltage conflicts with the product lock; HOLD and preserve evidence.
- `VOLTAGE_SOURCE_CONFLICT`: linked source rows disagree on voltage; HOLD.
- `VOLTAGE_SECTION_UNRESOLVED`: threshold family has no parseable section; HOLD.
- `VOLTAGE_THRESHOLD_GAP`: section falls in an undefined interval; HOLD.
- `VOLTAGE_POWER_SMALL_SECTION_HOLD`: small-section power cable lacks an applicable default; HOLD.
- `VOLTAGE_EVIDENCE_MISSING`: project/series evidence is required; HOLD.

## Independent validation and release

The primary matrix and `voltage_independent_validator.py` use separate rule tables/parsers. Both run on serialized aggregated output in the iterative release validators. Source-row voltage is compared through source_row_ids. Authorized project overrides are exact-match and scoped.

CI must include:
1. every locked family, both correct and incorrect voltage;
2. section boundary tests at 1.0, 1.25 and 1.5mm²;
3. source voltage preservation and source/profile conflict tests;
4. exact authorized override and unauthorized override tests;
5. medium-voltage preservation and small-section power HOLD;
6. deterministic-core parser parity tests;
7. end-to-end pipeline tests proving BLOCKED/HOLD suppresses release TSV.

Passing CI demonstrates implementation consistency against this repository's rule sources; it does not certify every manufacturer series or replace product technical agreements.
