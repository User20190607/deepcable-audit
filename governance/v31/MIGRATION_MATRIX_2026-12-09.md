# V31 Migration Decision Matrix — 2026-12-09

- Repository: `User20190607/deepcable-audit`
- Target integration line: `fix/v31-version-locked-runtime`
- Reviewed target HEAD before this document: `31bc4edc56d326793dc2d99772666a48bcaf4bed`
- Decision type: asset-level migration triage; not merge authorization.
- Safety: no source branches changed, no PRs closed, no merges, no registry activation, no history rewrite.

## 1. Findings from the second-stage review

### Repository release metadata
- GitHub Releases endpoint returned an empty list.
- Git tag ref listing returned an empty list.
- No formal tagged release was found in this inspection. The connector could list Git refs for tags but did not expose the tags endpoint through its approved fetch interface; the Git matching-refs result was empty.
- Therefore, use commit SHAs and manifests as the current reproducibility anchors; do not infer that a numbered release has been published.

### Current V31 CI evidence
On target HEAD `31bc4edc56d326793dc2d99772666a48bcaf4bed`, both workflows completed successfully:
- V31 deterministic pipeline: run 48328173161 — success.
- V31 Version-Locked Runtime: run 48328173138 — success.

Immediately before the inventory commit, both workflows failed on commit `56c41784950f3f4ac5f7c646c60bde5367067ee4` because `tests/v31/test_execution_rule_assets.py` expected seven pinned modules while the execution manifest loaded six. The current target HEAD has the corrected test/inventory expectation and both workflows pass. Treat this as a resolved regression on the latest inspected commit, not as proof that all future migrations are safe.

Workflow links:
- https://github.com/User20190607/deepcable-audit/actions/runs/48328173161
- https://github.com/User20190607/deepcable-audit/actions/runs/48328173138
- Failed predecessor: https://github.com/User20190607/deepcable-audit/actions/runs/48272720994
- Failed predecessor: https://github.com/User20190607/deepcable-audit/actions/runs/48272720964

## 2. Migration decision matrix

Status meanings:
- `ALREADY_IN_V31`: target V31 contains the reviewed artifact/lineage; do not cherry-pick it again.
- `CANDIDATE_FOR_ADAPTATION`: useful source exists, but V31 integration, semantics or evidence must be reviewed first.
- `KEEP_AS_CONTROL`: retain unchanged as V30.1 comparison baseline.
- `DEFER`: design/evidence incomplete or status prohibits production activation.
- `NO_MIGRATION`: redundant, obsolete or not useful to copy as-is.

| Source | Capability / asset | Evidence in current V31 | Decision | Required action |
|---|---|---|---|---|
| V30.1 pinned baseline | Canonical reference runtime and tests | `V31/baseline/v30_1_baseline_manifest.json` pins commit `9feeca6998c8064ccac451a7362d025b01bfb095` | KEEP_AS_CONTROL | Never silently advance this commit; create a new baseline record for any approved baseline refresh |
| V30.1 nominal-size registry | Nominal conductor section values | V31 inherited manifest pins exact blob `2b457c8b1a3e76645ed552eb52fc1fa18ae5859f`; current branch file SHA matches | ALREADY_IN_V31 | Keep in-place inheritance; retain provisional status and require conductor-class/product-standard crosswalk before broad claims |
| V30.1 auxiliary-core sizing registry | Common auxiliary-core pairings | V31 inherited manifest pins exact blob `e7b17837a9910cedc0e2c0dce31fac0d5ebaa78f`; current branch file SHA matches | ALREADY_IN_V31 | Keep in-place inheritance; preserve user-reference / not-standard-verified status |
| V30.1 full rulebook `registry.json` | General voltage and mapping rules | V31 inherits only the two explicit registries above; V31 has its own runtime manifest and voltage profile registry | NO_MIGRATION wholesale | Compare rule-by-rule; do not import the entire V30.1 registry or its legacy runtime bindings |
| PR #14 / `feat/v30.1-herd-v1` | HERD historical error regression corpus: 16 adjudicated, 5 defect observations, 3 pending | No `HERD` or `historical_errors` path in current V31 tree | CANDIDATE_FOR_ADAPTATION — highest priority | Port anonymized dataset/schema and integrity test into V31 test/data governance. Preserve all three evidence classes; only adjudicated cases block correctness; defect observations are characterization-only; pending cases remain unscored |
| PR #15 / `feat/v30.1-gbt19666-registry` | GB/T 19666 Table 1/2/3 characteristic combinations | Dedicated V30.1 registry absent in V31 tree. V31 combustion mapping registry is an enterprise-authorized alias/mapping asset, not a substitute for a normative combination whitelist | CANDIDATE_FOR_ADAPTATION | Create/port a separate V31 standard-characteristic registry only after source-text review. Keep printed source anomalies non-admissible/HOLD; never turn order-derived candidates into automatic accepted combinations |
| PR #12 / `feat/v30.1-authorized-control-cable-material-mapping` | Conditional WDZ control-cable material-exclusion mappings | V31 product identity master lists KYJV/KYJVP families and targets, but manifest marks that registry as draft/not production-enabled; no equivalent active V31 conditional mapping rule was found in the inspected active combustion mapping registry | CANDIDATE_FOR_ADAPTATION | Port exact family list, material-exclusion trigger, evidence requirement, structure/armor preservation, exclusions, and HOLD behavior. Keep candidate until user scope and independent tests are verified; do not activate merely because product families exist in the identity registry |
| PR #13 / `feat/v30.1-deep-parser-design-m1-m3` | Lexical analyzer, field segmenter, product-family recognition design | No M1–M3 design files in current V31 tree; V31 has SOF data model/interface and deterministic preflight/pipeline contracts | CANDIDATE_FOR_ADAPTATION | Reconcile data model and interfaces with V31 SOF. Keep parsing/recognition separate from normalization, inference and authorization. Design-only review before implementation |
| PR #16 / `v31/sof-1.0-design` | SOF-1.0 design package and V31 rule/runtime work | SOF docs and V31 modules/registries exist in current V31 tree; branch compare shows this branch has no commits ahead of current V31 runtime branch (it is behind) | ALREADY_IN_V31 for target runtime lineage | Do not cherry-pick again. PR #16 remains open against `v31/architecture-freeze-0.1`; review its PR metadata/diff carefully before deciding whether to close or retain as a design review record |
| PR #6 / `v31/architecture-freeze-0.1` | V31 architecture and baseline acceptance contracts | Architecture and baseline documents are present in current V31 tree; PR remains draft and targets V30.1 | ALREADY_IN_V31 for target runtime lineage; design review remains open | Do not merge into V31 runtime blindly. Preserve its review status and use its architecture contract as reference |
| V31 active CPM registry | User-authorized prefix/model mappings | Active V31 registry version 1.1.1, exact SHA pinned by runtime manifest | KEEP_AS_V31_SOURCE_OF_TRUTH | Do not replace with the GB/T whitelist or duplicate V30.1 aliases; preserve exact scope and guardrails |
| V31 low-smoke product-family registry | Candidate low-smoke product-family relationships | Runtime manifest explicitly says candidate, not production-enabled | DEFER | Keep candidate state until product-standard and manufacturer evidence is reviewed |
| V31 product-identity master | Product-family identities, including control-cable families | Runtime manifest explicitly says draft candidate, not production-enabled | DEFER | Use for recognition/identity only within its approved draft contract; no implicit material mapping activation |
| PRs #7/#10/#11 | Previously merged user-confirmed mappings | Their changes are already part of V30.1 history; related V31 mapping assets require rule-level comparison | CANDIDATE_FOR_ADAPTATION | Deduplicate by stable rule ID, exact authority, product family and scope; do not replay whole PRs |
| V30 / V28.5 / Beta2 archives | Historical engines, docs and defect behavior | Current V31 baseline policy explicitly prohibits V30.0/Beta2 runtime fallback | KEEP_AS_ARCHIVE / selective evidence extraction | Extract only adjudicated rules, regression examples and design insights; never add implicit runtime fallback |
| Experimental Qwen / warehouse branches | One-off refactors and tracked bytecode artifacts | Branch diffs include tracked `__pycache__/*.pyc` files | NO_MIGRATION wholesale | Inspect only any unique source-code change; do not import bytecode artifacts |

## 3. Important PR-description mismatch

PR #16's description says it is a design package and that no runtime tools or V30.1 modifications are included. Its changed-file list also contains:
- edits to root `normalizer.py`, `parser.py`, `spec.py`, `tokenizer.py`, `validation.py`, and `cable_rules.py`;
- new `tools/v31/preflight.py`, registry loaders/gates, rule-freeze and runtime modules;
- new V31 registries, schemas and tests.

This is not purely documentation-only. The current V31 runtime branch already contains this branch's history, so do not infer from the PR title/body that its changes are only design docs. Any future review must inspect the actual patch and preserve the distinction between legacy root modules and the V31 execution path.

## 4. Priority order for controlled migration PRs

1. **HERD regression evidence (PR #14):** highest priority because it improves regression protection without requiring immediate production rule activation. Port data/schema/tests with evidence-class separation and privacy review.
2. **GB/T 19666 whitelist (PR #15):** next, as a separate normative registry. Keep it distinct from user-authorized mapping rules and preserve anomalies as HOLD.
3. **Conditional control-cable mapping (PR #12):** migrate only after exact rule scope and user authorization are checked against V31 identity/product registry. Candidate status until tests pass.
4. **Deep parser design (PR #13):** reconcile M1–M3 contracts with V31 SOF before implementation.
5. **Legacy mapping PRs (#7/#10/#11 and fixes):** deduplicate against V31 active and candidate registries, then migrate only genuinely missing rules.

Do not merge these source PRs directly into V31. Create small V31-targeted PRs after the migration adapters and test oracles exist.

## 5. Required evidence for each migration item

Each item in the final migration ledger must include:
- source branch, PR and immutable source commit SHA;
- exact source file path and blob SHA;
- target V31 path or inherited source path;
- rule ID and owning registry;
- source standard / user authorization / project scope;
- status (ACTIVE, CANDIDATE, DRAFT, DEPRECATED);
- independent tests and golden-case classification;
- V30.1 versus V31 dual-run result;
- migration decision and reviewer.

## 6. Current phase-2 completion

- [x] GitHub Releases inventory: no releases returned.
- [x] Git tag ref inventory: no tag refs returned.
- [x] Current V31 target commit CI: both workflows passed.
- [x] Previous CI failure root cause identified and current test correction verified by successful latest runs.
- [x] Exact inherited V30.1 registry blob SHAs verified against V31 manifest.
- [x] PR #12/#13/#14/#15/#16/#6 changed-file inventories inspected.
- [x] Initial migration decisions recorded.
- [ ] Full semantic review of every unique V30.1 branch commit.
- [ ] Complete review of all merged PR patches and historical source evidence.
- [ ] Port HERD into V31 test governance.
- [ ] Port GB/T 19666 whitelist into a separate V31 candidate registry.
- [ ] Implement conditional control-cable mapping under V31 authorization gates.
- [ ] Run V30.1/V31 dual-run and obtain explicit cutover approval.

## 7. Safety decision

No merges, cherry-picks, branch deletions, PR closures, tag changes, runtime edits, or registry activation were performed as part of this phase-2 inventory. The matrix is a prioritized review plan, not an approval to execute all listed migrations.
