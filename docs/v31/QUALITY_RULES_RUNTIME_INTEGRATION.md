# V31 Quality Rules Runtime Integration

Status: implemented on \`fix/v31-version-locked-runtime\`; CI acceptance required before release.

## Connected validators

| Domain | Runtime | Rule/evidence boundary | Release behavior |
|---|---|---|---|
| N / PE / PEN | \`tools/v31/npe_pen_validator.py\` | Inherits the V30.1 user-confirmed auxiliary sizing reference. This is an engineering comparison table, not a verbatim national-standard clause. | Below-reference, unknown N/PE roles, unsupported structure and true PEN without dedicated criteria = HOLD; above-reference = WARN. |
| RYJS / RYJSP | \`tools/v31/twisted_pair_validator.py\` | Model notation and quantity arithmetic are separate. RYJS 4-core factor 2; RYJS 7-core factor 4. RYJSP requires pairs × 2 × section notation. | Unsupported structures and invalid RYJSP notation = HOLD. Source model is retained; pair-equivalent structure is recorded separately. |
| BYJ / BYJR | \`tools/v31/byj_circuit_validator.py\` | A 3×S circuit expression expands into three 1×S single-core rows. Each conductor retains the full circuit length; aggregation conserves three conductor-lengths. | Invalid colour count = HOLD; no inferred conductor colours. |
| Colour / phase | \`tools/v31/color_phase_validator.py\` | Validates explicit CN phase sequence (黄/绿/红) or VDE sequence (棕/黑/灰), with blue N and 黄绿双色 PE; allocates L1/L2/L3/N/PE only when supplied sequence is unambiguous. Segment totals use Decimal. | Unknown, conflicting or incomplete explicit assignments = HOLD; no automatic colour invention. |
| Source lineage / patches | \`tools/v31/provenance.py\`, \`tools/v31/rule_freeze.py\` | Per-row source and normalized fingerprints, rule IDs, registry hashes, source reference/hash, patch before/after, actor, reason and authorization reference. A patch must resolve to a CONFIRMED append-only Decision Log event with matching actor and scope. | Missing Decision Log, unconfirmed event, row/scope mismatch or unsupported patch field = BLOCK/HOLD; no silent overwrite. |

## Mandatory orchestration

\`tools/v31/pipeline.py\` invokes the validators before aggregation and TSV release. Independent checks in \`tools/v31/independent_quality_audit.py\` independently reconstruct N/PE/PEN, RYJS quantity factors and BYJ expansion. HOLD/BLOCK suppresses TSV; WARN is retained in the audit report.

Executable modules are pinned by \`registries/v31/execution_rule_manifest.v1.json\`; \`tools/v31/execution_rule_assets.py\` verifies exact Git blob hashes before processing. A changed, missing or uncommitted pinned module fails closed.

## Known boundaries

- True PEN is deliberately not declared compliant. Dedicated PEN criteria must be sourced from the applicable current standard and project design evidence before this gate can PASS.
- The N/PE auxiliary sizing table is a user-confirmed common-pairing reference. It is not a statutory pass/fail table.
- Colour assignment is performed only from explicit source colours; it does not infer missing phases from a circuit label.
- The BYJ expansion currently targets explicit 3×S input notation. Ambiguous multi-segment or role-labelled forms remain for review.
- Source SHA-256 is computed from the actual file when \`source_metadata.path\` is supplied; otherwise it is a canonical JSON fingerprint of the supplied source rows and is labelled accordingly.
- This implementation does not claim full production readiness until historical real-list replay and standards-backed PEN verification are completed.

## Acceptance

Run:

\`\`\`bash
python -m unittest discover -s tests/v31 -v
\`\`\`

The V31 deterministic pipeline and version-locked runtime workflows must both pass. The current CI suite includes the five newly connected rule domains.
