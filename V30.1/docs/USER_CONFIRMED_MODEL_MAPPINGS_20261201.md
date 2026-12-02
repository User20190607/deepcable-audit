# User-confirmed model mappings — 2026-12-01

## Scope

These are user-confirmed global model normalization rules for the V30.1 cable-list workflow. They transform model text only. They do not change conductor sections, voltage unless explicitly shown by the mapping, quantities, units, row order, or source-row lineage.

## YJY prefix completion

| Source form | Canonical prefix | Example |
|---|---|---|
| `YJY` | `WDZ-` | `WDZ-YJY-0.6/1kV 3×6+1×4` |
| `N-YJY` | `WDZN-` | `WDZN-YJY-0.6/1kV 4×4` |
| `ZA-YJY` | `WDZA-` | `WDZA-YJY-0.6/1kV 3×50` |
| `ZAN-YJY` | `WDZAN-` | `WDZAN-YJY23-0.6/1kV 3×4` |
| `ZB-YJY` | `WDZB-` | preserve grade and add WDZ |
| `ZC-YJY` | `WDZC-` | `WDZC-YJY-0.6/1kV 4×16` |

The YJY product family is PE/polyolefin-sheathed. The prefix completion preserves the source fire grade and does not authorize unrelated product families to receive a WDZ prefix.

## Product-code corrections

- `YJRV` → `YJVR` (user-confirmed soft-conductor designation).
- `YJ(F)E` → `WDZ-YJ(F)Y`.
- `YJFER` → `YJ(F)YR`.
- `YJY22` → `YJY23`, followed by the applicable prefix completion.
- Existing `N-NH` → `N-` preprocessing remains authoritative.
- `N-YJLV` is a valid user-confirmed fire-resistant aluminium-conductor cable designation; do not reject it solely because its conductor is aluminium.

## Governance and validation

- Rule Registry ID: `PREFIX-WDZ-YJY`.
- Runtime preprocessing records each applied mapping in `preprocessing_audit`.
- Independent prefix validation checks each YJY source row against the prefix derived from its source grade and output lineage.
- Positive, negative, armor-correction and product-mapping cases are included in V30.1 tests.
- No quantity transformation is coupled to any of these model mappings.


## Additional user authorization — 2026-12-02

- Global power-cable mapping: `YJE` → `YJY`.
- Apply the existing YJY prefix-completion rule after mapping: bare `YJE` receives `WDZ-`; source grades such as `N`, `ZA`, `ZAN`, `ZB`, and `ZC` retain their grade and receive the corresponding `WDZ` prefix; already complete `WDZ*`/`WDU*` prefixes are preserved.
- Preserve voltage, core count, conductor section, quantity, unit, row order, and source lineage.
- Exact product-token mapping only; `YJ(F)E` and `YJFER` remain separate mappings.


## Control-cable mapping authorization — 2026-12-02

The user authorized groups A–D, but explicitly rejected unconditional mappings. The trigger is either (1) a confirmed material-exclusion conflict, such as a low-smoke halogen-free WDZ grade combined with a PVC product code V, or (2) explicit material wording / supplier technical documentation confirming the required halogen-free polyolefin construction.

Authorized mappings, preserving exact WDZ grade prefix and structure:
- KYJV → KYJY
- KYJVP → KYJYP
- KYJVP2/P3/P4 → KYJYP2/P3/P4
- KYJV22 → KYJY23
- KYJV32 → KYJY33
- KYJVP2-22 → KYJYP2-23

Scope of source prefixes: WDZ, WDZA, WDZB, WDZC, WDZD, WDZN, WDZAN, WDZBN, WDZCN, WDZDN. Do not map bare ZA/ZB/ZC/ZD/N-KYJV or unprefixed KYJV merely because of the family name. Do not extend to KYJVR/KYJVRP or other unlisted structures. Preserve voltage, cores, sections, quantity, unit, row order, and source lineage. Structural mismatch is HOLD. If explicit material-description evidence is not represented in structured input, do not infer the trigger; HOLD for evidence review.
