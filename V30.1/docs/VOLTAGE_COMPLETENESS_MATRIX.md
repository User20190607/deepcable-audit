# V30.1 Mandatory Voltage Completeness Matrix

Version: V30.1-VOLTAGE-1.1

## Source and precedence

This matrix is a machine-readable transcription of the voltage-default rules already present in the cable-standardization prompt (V29.1 M4 and inherited voltage family tables). It is not a new policy invented by the validator.

Precedence:
1. Explicit voltage in the source: preserve and validate; do not silently replace it.
2. Explicit project/row mapping or user adjudication: apply only within its exact scope.
3. Missing voltage: apply the matching prompt family default below.
4. No matching family, ambiguous family/section, or conflicting evidence: HOLD; never borrow a neighboring family's voltage.

## Prompt-derived matrix

| Product family | Missing-voltage default | Condition / note |
|---|---|---|
| BV, BVR, RV, BYJ, BYR, BYJR, RYJ | ≤1.0mm²: 300/500V; ≥1.5mm²: 450/750V | 1.0–1.5 gap is not defined; hold. Apply only to exact family and recognized section. |
| BVV, BLVV | 300/500V | Keep separate from BV/BVR. |
| RVV, RYJY, RYY, JHS | 300/500V | Do not merge RYY and RYJY as product identities; voltage default happens to match. |
| RVS, RYJS, RYS, RVVP, RVSP, RYSP, RYJSP, RVVSP, RYYSP, RYYP | 300/300V | Preserve each product identity and its structure. |
| KVV, KVVR, KVVP, KYJY, KYJYP, KYY | 450/750V | Control-cable family. |
| YJV, YJY, VV, YJLV and covered armor variants | 0.6/1kV | Low-voltage power cable only; medium-voltage products retain explicit voltage and missing system rating is HOLD. |
| Mineral cable families | No blanket default in V28.5 evidence table; V29.1 prompt family summary says low-voltage mineral 0.6/1kV | Confirm exact series and scope; do not blanket-apply to every mineral product. |
| PV1-F | Project/series DC rating | No blind DC1500V insertion without exact series/project evidence. |
| CAT6, CAT5E, coax, optical fiber | No power-cable voltage insertion | Data/weak-current cable. |

## Mandatory findings

- VOLTAGE_MISSING: a known family has an applicable default but output voltage is absent.
- VOLTAGE_MISMATCH: explicit output voltage conflicts with the applicable prompt default or project rule.
- VOLTAGE_SECTION_UNRESOLVED: threshold family lacks a parseable conductor section.
- VOLTAGE_THRESHOLD_GAP: section falls in an interval not defined by the prompt.
- VOLTAGE_EVIDENCE_MISSING: family requires exact project/series evidence or no applicable default is defined.

## Execution requirements

1. Run after normalization and again independently over serialized output.
2. Feed all findings into Iterative Agent Loop and Release Gate.
3. Record family, section, actual voltage, expected voltage, rule source, and scope.
4. Explicit source voltage and project exceptions take precedence, with conflicts surfaced rather than silently overwritten.
5. A product-family voltage rule must never be inferred from a similar spelling or adjacent family.
6. Add Golden Dataset positive and negative cases for every family and threshold boundary.
7. CI success validates code behavior only; it does not prove all manufacturer product variants are covered.

## Known limitation

The prompt provides family defaults, not a complete catalogue of every manufacturer's product series. The matrix must preserve those conditions and exceptions rather than turning "common" values into unconditional standards claims.
