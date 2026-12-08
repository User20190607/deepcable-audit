# CPCE Product Identity Master Registry — Inventory Review

- Registry: `PRODUCT_IDENTITY_MASTER_REGISTRY`
- Version: `0.1.0`
- Status: **DRAFT_CANDIDATE_NOT_PRODUCTION_ENABLED**
- Registry file: `registries/v31/product_identity_master_registry.v0.1.0.json`
- Branch: `v31/sof-1.0-design`

## 1. Scope

This master registry consolidates product-family identity references from:
1. V30.1 voltage rule registry (excluding category placeholders such as POWER, CONTROL, COMPUTER, MINERAL and NO_POWER_VOLTAGE);
2. V31 low-smoke product-family candidate registry;
3. GB/T 9330-2020 Table 1 and Table 2 control-cable model designations;
4. YJV and YJY power-cable identities referenced to the GB/T 12706 series.

It does not merge combustion-prefix authorization, voltage completion, size-range approval or certification into product identity.

## 2. Inventory result

- Unique product-family identity records: **57**
- Existing V30.1 voltage-registry product-family keys: **27**
- V31 low-smoke candidate product-family keys: **20**
- GB/T 9330-2020 control-cable model designations represented: **26**
- Power-cable base identities explicitly added: **YJV, YJY**

These source counts overlap and must not be added together.

## 3. Newly completed identities

### Power cable
| Base code | Identity |
|---|---|
| YJV | Copper conductor (omitted in code) / XLPE insulation / PVC sheath |
| YJY | Copper conductor (omitted in code) / XLPE insulation / PE or polyolefin sheath |

Reference: GB/T 12706.1-2020 and relevant GB/T 12706 series model designation provisions. Voltage, core count, cross-section and construction variant still require the applicable part and product evidence.

### Control cable — GB/T 9330-2020 model designations
| Family | Model codes |
|---|---|
| PVC insulated / PVC sheathed | KVV, KVV22, KVV32 |
| PVC insulated / PVC sheathed, screened | KVVP, KVVP2, KVVP3, KVVP4, KVVP2-22 |
| PVC insulated / PVC sheathed, flexible | KVVR, KVVRP |
| XLPE insulated / PVC sheathed | KYJV, KYJV22, KYJV32 |
| XLPE insulated / PVC sheathed, screened | KYJVP, KYJVP2, KYJVP3, KYJVP4, KYJVP2-22 |
| XLPE insulated / PE or halogen-free polyolefin sheathed | KYJY, KYJY23, KYJY33 |
| XLPE insulated / PE or halogen-free polyolefin sheathed, screened | KYJYP, KYJYP2, KYJYP3, KYJYP4, KYJYP2-23 |

The screen, armour and sheath meanings are position-sensitive. The model code must be parsed as a complete code; individual digits must not be globally substituted.

## 4. Status semantics

- `STANDARD_MODEL_CODE_CONFIRMED`: model designation and stated basic construction are supported by the referenced standard table. This does **not** approve every voltage, size, manufacturer variant or combustion prefix.
- `EXISTING_REGISTRY_REFERENCE_ONLY`: already present in V30.1 voltage rules; this registry does not assert a complete construction description.
- `LOW_SMOKE_CANDIDATE_ONLY`: present in the V31 low-smoke candidate registry; not an approved low-smoke product or prefix combination.

For low-smoke candidates such as KYJY/KYJYP/KYJYP2/KYJY23/KYJY33, confirmation that the base model code exists in GB/T 9330-2020 does not automatically approve a WDZ/WDZA/WDZB/WDZC/WDZD or fire-resistant combination. That remains a separate evidence and compatibility decision.

## 5. Standards watch

- GB/T 9330-2020 is recorded as current in the National Standard Information Public Service Platform. A revision plan 20257007-T-604 is in progress; the registry must be reviewed when a replacement standard is formally published.
- GB/T 12706.1-2020 is recorded as current; its latest review conclusion is revision. Monitor for a replacement edition.
- The 35 kV Part 3 model appendix must not be used to infer requirements for 0.6/1 kV or other voltage classes.

## 6. Explicit non-goals and HOLD conditions

This inventory does not:
- add combustion prefixes;
- infer B1/B2 from WDZB/WDZC;
- infer N/NJ/NS from the base model;
- complete rated voltage from a neighbouring family;
- approve conductor/core-count or cross-section ranges;
- authorize product-family substitution;
- claim manufacturer certification or test compliance.

Missing product standard, manufacturer-specific code definition, voltage profile, size range or construction evidence remains HOLD.

## 7. Next gate

Before production use:
1. Bind exact standard clauses and editions for each activated family.
2. Add voltage and size profiles only with exact-family evidence.
3. Build product × combustion compatibility records.
4. Add positive, negative and near-neighbour confusion Golden tests.
5. Run the independent validator and V31 Release Gate.
