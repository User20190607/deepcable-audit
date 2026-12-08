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


## 8. Source correction — T/CTBA 006.2—2025 draft Appendix A

The Library copy of `塑料绝缘控制电缆.pdf` was reopened and pages checked directly. The source identifies itself as T/CTBA 006.2—2025 and the supplied document context identifies it as a draft for comments. Appendix A is explicitly **informative**.

Exact source locations:
- PDF pages 35–36, printed pages 27–28: Table A.1, common cable models.
- PDF page 36, printed page 28: Table A.2, common specifications and footnotes.

Table A.1 contains exactly **29** model codes:
- PVC-insulated control cables (11): KVV, KVVP, KVVP2, KVVP3, KVVP4, KVV22, **KVVP-22**, KVVP2-22, KVV32, KVVR, KVVRP.
- XLPE-insulated control cables (16): KYJV, KYJVP, KYJVP2, KYJVP3, KYJVP4, KYJV22, KYJVP2-22, KYJV32, KYJY, KYJYP, KYJYP2, KYJYP3, KYJYP4, KYJY23, KYJYP2-23, KYJY33.
- Fluoroplastic-insulated control cables (2): **KFF, KFFP**.

This corrects the earlier inventory omissions: `KVVP-22`, `KFF`, and `KFFP` have now been added as distinct records. Preserve the exact `KVVP-22` spelling: its source name specifies braided screen plus steel-tape armour; it is not interchangeable with `KVVP2-22` (copper-tape screen plus steel-tape armour).

The source footnotes state:
- Flame-retardant, low-smoke halogen-free flame-retardant, fire-resistant and combined-performance model names/codes are to be composed on the basis of the listed models according to GB/T 19666.
- For the specified low-smoke halogen-free flame-retardant and fire-resistant cables, sheath code `Y` or `3` denotes halogen-free polyolefin sheath.

**Evidence boundary:** T/CTBA 006.2—2025 is treated here as a draft group-standard source and Appendix A as informative material. Its 29-model list is a source-backed candidate inventory, not a mandatory national-standard catalogue or product certification. KFF/KFFP also reference TICW/03—2009 in the document's normative-reference list.

Table A.2 has been extracted as a separate pending task. Its core-count ranges vary by model group and conductor cross-section; do not flatten them into a single generic control-cable range. The exact matrix must be transcribed and independently checked before registration.


## 9. Appendix A.2 specification matrix transcribed

The registry now contains eight model-group profiles for Appendix A.2, with eight exact conductor cross-section columns (0.5, 0.75, 1.0, 1.5, 2.5, 4, 6, 10 mm²). Core-count intervals are stored per exact cross-section, not only as merged display ranges.

- A.2 contains **8 model groups covering 28 model codes**.
- A.1 contains 29 model codes. `KVVP-22` appears in A.1 but is not listed in any A.2 model group; it must remain without an A.2 common-specification profile. Do not borrow the `KVVP2-22` range.
- `KVVRP`: 2–61 cores for 0.5–1.0 mm²; 2–48 cores for 1.5–2.5 mm².
- Dashes are preserved as “not listed in this informative common-specification table”, not converted to zero or a universal prohibition.
- Source: PDF page 36, printed page 28, Appendix A (informative), Table A.2.

Status: **TRANSCRIBED_PENDING_CELL_AUDIT**. The structured profiles are committed, but the independent cell-by-cell visual audit remains a release-gate item. These are common specifications in a draft group-standard document, not universal mandatory limits.
