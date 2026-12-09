# V31 Unified Version Convergence — Initial Inventory

- Inventory date: 2026-12-09
- Repository: `User20190607/deepcable-audit`
- Canonical review branch for this inventory: `fix/v31-version-locked-runtime`
- Inventory base commit: `4188b89990920ee371b4b7a4f02802a2c4324c7d`
- Scope: read-only inventory and migration planning.
- Explicit exclusions: no branch merges, no code migrations, no branch deletion, no tag deletion, no changes to runtime or registry assets.

## 1. Executive assessment

The repository has 18 branches and 16 pull requests in the inspected listing. The history is split across a legacy `main` line, V30.1 baseline and feature lines, and a V31 runtime/architecture line. These are not safe to merge wholesale.

Recommendation: treat `fix/v31-version-locked-runtime` as the canonical V31 integration/review line, while retaining V30.1 as a pinned read-only control baseline until a formally approved dual-run and cutover. Migrate *capabilities and evidence* selectively, not entire branch histories.

## 2. Branch inventory

The following commit-distance figures are GitHub compare results with V31 runtime branch as the base. They are useful for orientation, not a merge plan; compare results can include overlapping ancestry and do not imply that every listed commit or file should be merged.

| Branch | Commits ahead of V31 | Commits behind V31 | Initial classification |
|---|---:|---:|---|
| `fix/v31-version-locked-runtime` | — | — | Canonical V31 runtime/review line |
| `v31/architecture-freeze-0.1` | 0 | 165 | Architecture specification; draft PR #6 |
| `v31/sof-1.0-design` | 0 | 76 | SOF-1.0 design; draft PR #16, based on architecture branch |
| `v30.1` | 7 | 169 | Protected control baseline candidate; inspect unique commits before migration |
| `v30.1-candidate` | 13 | 451 | Earlier/alternate V30.1 implementation and rulebook |
| `feat/v30.1-authorized-control-cable-material-mapping` | 11 | 169 | Conditional mapping capability; PR #12 |
| `feat/v30.1-deep-parser-design-m1-m3` | 15 | 169 | Parser design contract; draft PR #13 |
| `feat/v30.1-gbt19666-registry` | 15 | 169 | GB/T 19666 registry and tests; draft PR #15 |
| `feat/v30.1-herd-v1` | 19 | 169 | Historical error regression dataset; draft PR #14 |
| `fix/v30.1-authorized-wdz-yjv-mappings-20261201` | 8 | 169 | Authorized mapping fix; compare against merged PRs #7/#10 |
| `fix/v30.1-authorized-yje-mapping-20261202` | 7 | 169 | Authorized YJE mapping fix; compare against merged PR #11 |
| `fix/v30.1-prefix-audit-ci-20261201` | 4 | 169 | Prefix audit/CI changes; inspect overlap with V31 workflows |
| `fix/v30.1-prefixed-special-product-mappings-20261201` | 5 | 169 | Special product mapping fix; inspect overlap with V31 registries |
| `merge/v30.1-user-confirmed-model-rules-20261201` | 10 | 169 | User-confirmed model rules; candidate source for rule evidence |
| `merge-pr1-pr3` | 0 | 459 | Old integration branch; appears behind V31 |
| `main` | 2 | 451 | Legacy default branch; strongly diverged from V31 |
| `qwen-code-f9355e3b-d3fe-4937-b3fc-a3b6d6f84674` | 1 | 459 | Experimental branch; includes tracked bytecode artifacts |
| `warehouse-code-refactoring-85362` | 1 | 459 | Experimental refactor; includes tracked bytecode artifacts |

### Branch governance finding

The canonical V31 branch is currently **not protected** according to the branch metadata inspected: protection is disabled and required status checks are off. This should be corrected in a separate, explicitly approved governance change after verifying that the V31 CI workflows cover the intended PR target. Do not change branch protection as part of this inventory commit.

## 3. Pull request inventory

| PR | Title / scope | State | Head → base | Initial treatment |
|---:|---|---|---|---|
| #16 | SOF-1.0 skill optimization framework design | Open, draft | `v31/sof-1.0-design` → `v31/architecture-freeze-0.1` | Review design; do not merge directly into runtime yet |
| #15 | GB/T 19666 characteristic registry | Open, draft | `feat/v30.1-gbt19666-registry` → `v30.1` | Candidate rule asset; verify source anomalies and whitelist tests |
| #14 | HERD historical error regression dataset | Open, draft | `feat/v30.1-herd-v1` → `v30.1` | High-value regression evidence; preserve adjudication status distinctions |
| #13 | Deep parser design M1–M3 | Open, draft | `feat/v30.1-deep-parser-design-m1-m3` → `v30.1` | Design contract only; assess compatibility with V31 parser boundary |
| #12 | Conditional control-cable mappings | Open | `feat/v30.1-authorized-control-cable-material-mapping` → `v30.1` | High-value conditional mapping candidate; retain HOLD/evidence constraints |
| #6 | V31 accuracy-first hybrid architecture specification | Open, draft | `v31/architecture-freeze-0.1` → `v30.1` | Architecture and acceptance contract; review as V31 design lineage |
| #11 | Authorized global YJE→YJY mapping | Closed, merged | V30.1 fix branch → V30.1 | Inspect resulting canonical rule and tests |
| #10 | Confirmed WDZ-YJV→WDZ-YJY mappings | Closed, merged | V30.1 fix branch → V30.1 | Inspect resulting canonical rule and tests |
| #9 | YJ(F)E / YJFER normalization fixes | Closed, merged | V30.1 fix branch → V30.1 | Inspect resulting mapping and regression evidence |
| #8 | V30.1 prefix audit lineage and registry test counts | Closed, merged | V30.1 fix branch → V30.1 | Preserve audit lineage/test corrections |
| #7 | User-confirmed YJY and product-code rules | Closed, merged | merge branch → V30.1 | Inspect canonical merged result |
| #5 | Staged AST pipeline refactor | Closed, merged | legacy refactor → legacy base | Compare useful parser architecture with V31 implementation |
| #4 | Task-generated update | Closed, not merged | Historical | Archive; inspect only if unique content is found |
| #3 | Task-generated update | Closed, not merged | Historical | Archive; inspect only if unique content is found |
| #2 | Task-generated update | Closed, merged | Historical | Already integrated into its historical target; no wholesale replay |
| #1 | Task-generated update | Closed, not merged | Historical | Archive; inspect only if unique content is found |

PR descriptions are not proof of merge readiness. For open PRs, the PR body itself reports that some tests have not yet been run or that design review is pending.

## 4. Existing V31 version controls and inherited assets

V31 already has meaningful governance artifacts:

- `registries/v31/runtime_manifest.v1.json` pins V31 registries by Git Blob SHA and distinguishes active, provisional, and draft candidates.
- `registries/v31/execution_rule_manifest.v1.json` pins deterministic executable modules by exact Git Blob SHA.
- `registries/v31/inherited_registry_manifest.v1.json` explicitly references V30.1 canonical registry assets in-place and prohibits copying, forking, or silent recreation.
- `V31/baseline/v30_1_baseline_manifest.json` pins the initial V30.1 baseline to commit `9feeca6998c8064ccac451a7362d025b01bfb095`.
- The V31 baseline inventory document defines dual-run comparison, Golden admission rules, privacy limits, and cutover gates.

Explicitly inherited V30.1 registries:
1. Conductor Nominal Size Registry — `V30.1/v30core/rules/conductor_nominal_size_registry.json`
2. Auxiliary Core Sizing Registry — `V30.1/v30core/rules/auxiliary_core_sizing_registry.json`

Do not copy these into `registries/v31/` merely to make the directory self-contained. Their hashes and source-of-truth relationship are part of the current V31 design.

Important status distinctions from the V31 runtime manifest:
- Combustion Prefix Mapping Registry: active user-authorized ruleset.
- Flexible Cable Type Designation Registry: source transcription draft, not standard-verified.
- Low Smoke Product Family Registry: candidate, not production-enabled.
- Product Identity Master Registry: draft candidate, not production-enabled.
- Conductor Nominal Size Registry: provisional inherited asset.
- Auxiliary Core Sizing Registry: user-reference inherited asset.
- Voltage Profile Registry: active inherited rules pinned.

A migration must preserve these status boundaries. A registry being present in the repository does not mean it is approved for production execution.

## 5. Initial migration candidates

| Capability / asset | Likely source | V31 evidence | Recommendation |
|---|---|---|---|
| Conductor nominal sizes | V30.1 | Inherited manifest + hash pin | Keep as in-place inherited source; validate loader and use conditions |
| Auxiliary core sizing | V30.1 | Inherited manifest + hash pin | Keep as in-place inherited source; validate loader and use conditions |
| Voltage profiles | V31 + V30.1 baseline | V31 voltage registry | Verify semantic coverage against V30.1 voltage matrix; do not blindly replace |
| GB/T 19666 characteristic combinations | PR #15 | V31 combustion prefix registry and related docs | Compare rule-by-rule; preserve source anomalies as HOLD, not auto-accept |
| Conditional control-cable mappings | PR #12 | V31 mapping assets / quality rules | Migrate only approved conditions, exact structure gates and evidence requirements |
| User-confirmed YJY/product mappings | PR #7/#10/#11 and related fixes | V31 registries | Deduplicate by rule ID and authority; preserve authorization scope |
| HERD historical regression corpus | PR #14 | V31 tests and audit modules | Strong candidate; retain ADJUDICATED / DEFECT_OBSERVATION / PENDING_REVIEW classes |
| Deep parser M1–M3 design | PR #13 | V31 SOF/data model/interface docs | Reconcile contracts; keep lexical recognition separate from rule-driven normalization |
| SOF-1.0 design | PR #16 | V31 SOF docs and branch | Continue design review; implementation only after architecture and permission gates |
| Legacy AST parser refactor | PR #5 | V31 runtime pipeline | Reuse validated concepts, not legacy implementation wholesale |

## 6. CI and release-gate findings

The inspected workflow files show a possible trigger mismatch that needs correction planning:

- `.github/workflows/v31-deterministic-pipeline.yml`: push runs on `fix/v31-version-locked-runtime`, but pull requests are filtered to target `main`.
- `.github/workflows/v31-version-locked-runtime.yml`: push runs on `v31/**` and `fix/v31-version-locked-runtime`; pull requests are filtered to target `v31/**`, not the canonical `fix/v31-version-locked-runtime` branch.
- `.github/workflows/v30.1-regression.yml`: push runs on `v30.1`, while pull requests are filtered to target `main`.

This may leave PRs targeting V30.1 or the canonical V31 runtime without the intended required checks. Confirm actual GitHub Actions runs and intended PR base policy before changing workflow triggers.

The V31 runtime workflow uses Python 3.12, while the V31 deterministic workflow uses Python 3.11. This may be intentional, but the supported runtime matrix should be explicitly documented and tested.

The canonical V31 branch protection is currently disabled. Do not enable required checks until the workflow target mismatch is resolved and successful checks are observed.

## 7. Migration risks and non-negotiable controls

1. **No wholesale merge of V30.1 into V31.** The histories are substantially diverged; migrate by asset and semantic diff.
2. **Do not change V30.1 baseline silently.** The pinned commit must remain stable for reproducible dual-run.
3. **No registry duplication.** Inherited V30.1 registries remain canonical in their declared source paths unless a versioned migration is approved.
4. **Do not promote draft registries.** Presence in the V31 directory is not production authorization.
5. **Golden data is evidence-governed.** Only adjudicated cases count as scored accuracy gold; replay candidates and defect characterizations remain separately labelled.
6. **No customer source-data leakage.** Do not commit raw customer workbooks, private images, or raw chat exports to this public repository.
7. **No branch deletion or forced ref updates** during convergence.
8. **Every migrated rule requires** source/evidence, authorization scope, stable rule ID, tests, manifest/hash update, and review.
9. **V31 cutover requires dual-run evidence and explicit user approval.** CI passing alone is insufficient.

## 8. Recommended next phases

### Phase A — Complete the inventory
- Enumerate tags and releases.
- Inspect all branch-specific unique commits and complete changed-file lists.
- Review all open PR diffs and CI run outcomes.
- Verify whether V31 architecture and SOF draft PRs have been superseded by the canonical runtime branch or remain authoritative design sources.

### Phase B — Build the migration matrix
For every unique asset, record:
- source branch / PR / commit
- destination V31 path or inherited source path
- semantic owner and rule ID
- evidence and authorization scope
- status (ACTIVE / CANDIDATE / DRAFT / DEPRECATED)
- test coverage and replay result
- migration decision (KEEP / ADAPT / REJECT / DEFER)

### Phase C — Controlled migration PRs
Create small, reviewable V31-targeted PRs grouped by capability (registries, Golden/HERD data, validators, parser contracts, documentation). No direct merge to the runtime branch.

### Phase D — Dual-run and release governance
Run V30.1 and pinned V31 against identical immutable source snapshots, compare field-level outputs, resolve differences, validate rollback, and request explicit cutover approval.

## 9. Current completion status

- [x] Canonical V31 branch confirmed.
- [x] Branch inventory snapshot captured (18 branches).
- [x] PR inventory snapshot captured (16 PRs).
- [x] V31 runtime, execution, inherited-registry and V30.1 baseline manifests inspected.
- [x] Initial V31/V30.1/main divergence measured.
- [x] CI trigger and branch-protection risks identified.
- [ ] Tags and releases fully inventoried.
- [ ] All unique branch commits reviewed semantically.
- [ ] All open PR diffs and CI runs reviewed.
- [ ] Rule-by-rule migration matrix completed.
- [ ] No merges or deletions performed.

This document is an initial inventory, not a merge authorization or a declaration that V31 is production-ready.
