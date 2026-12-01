# V31 Architecture Specification
## Accuracy-First Hybrid Cable Standardization System

- Specification ID: V31-ARCH-001
- Specification version: 0.1.0
- Status: FROZEN BASELINE FOR IMPLEMENTATION
- Baseline: V30.1 branch
- Architecture choice: Hybrid (AI interpretation + deterministic execution)
- Optimization priority: Accuracy and prevention of false release
- Change policy: Amendments require an Architecture Decision Record (ADR), version increment, impact analysis and regression evidence.

> This document freezes the initial architecture and interface contracts. It does not claim that V31 modules have been implemented. Code development starts only after this specification is accepted. The V30.1 production path remains unchanged until V31 passes the dual-run acceptance gates.

---

## 1. Purpose and success criteria

V31 shall transform cable-list processing from an assistant-led formatting task into an auditable engineering workflow.

Primary objective: maximize correctness and minimize incorrect release (false release), while retaining traceability, reversibility and controlled human authorization.

The system shall:
1. Preserve immutable source material and batch boundaries.
2. Convert heterogeneous input into a canonical, evidence-linked data model.
3. Use AI for perception, semantic interpretation, ambiguity detection and bounded expert diagnosis.
4. Use deterministic code for parsing, normalization, transformations, arithmetic, aggregation, sorting and serialization.
5. Execute required and conditional validators through an explicit dependency-aware router.
6. Treat independent verification as a separately implemented check, not a second call to the same implementation.
7. Allow only authorized, schema-validated patches to derived data.
8. Run issue-scoped iterative loops with explicit stop conditions.
9. Release only when all required business and system-integrity gates pass.
10. Improve rules only through reviewed, tested and versioned governance.

### 1.1 Non-goals

V31 does not:
- Train or fine-tune a Transformer as part of cable-list processing.
- Implement shared-weight model recurrence or model-internal Loops.
- Let an LLM calculate authoritative quantities or directly edit raw source rows.
- Treat assistant output, OCR output or an unreviewed correction as ground truth.
- Infer project-specific substitutions, missing engineering intent, N/PE/PEN roles or authorization.
- Claim statistical accuracy from a small or unrepresentative Golden corpus.
- Replace V30.1 before the dual-run acceptance criteria are met.

## 2. Normative design principles

The following are architecture invariants.

### A1. Immutable source
Raw files, raw OCR text, original row values and source coordinates are immutable. Every derived value points back to one or more source records.

### A2. Batch isolation
A new source defaults to a new batch. Cross-batch merge, append, compare or update requires explicit user intent and a recorded scope declaration.

### A3. Separate interpretation from execution
AI may propose structured interpretations. Deterministic code validates syntax and executes approved transformations. AI output is never itself a release proof.

### A4. Separate model transformation from quantity transformation
A model mapping and a quantity/unit conversion are independent operations with separate rule IDs, evidence, before/after values and authorization. Neither implies the other.

### A5. Exact arithmetic
All authoritative quantity calculations use Python Decimal. Binary floating-point is prohibited for authoritative quantity, price or total calculations.

### A6. No silent correction
An unresolved ambiguity or unsupported engineering assumption produces HOLD. The system must not guess in order to complete a table.

### A7. Scoped rules
Every rule has provenance, scope, applicability conditions and effective version. A project mapping cannot silently become a global rule.

### A8. Independent verification
Critical invariants are checked by an independent implementation or an independent evidence path. Calling the same function twice is not independent verification.

### A9. Least privilege
AI experts have no direct GitHub write, filesystem write, customer-data mutation or release permission. They return typed proposals only.

### A10. Reproducibility
A run records source hashes, code commit, rule registry version/hash, configuration, model/provider metadata where applicable, validator IDs, findings, patches and release decision.

## 3. System boundary and responsibility split

| Concern | AI / probabilistic layer | Deterministic layer | Human authority |
|---|---|---|---|
| OCR and visual interpretation | Extract candidate text/rows and uncertainty | Validate structure and coordinates | Resolve unreadable/conflicting critical fields |
| Semantic parsing | Propose field interpretation | Parse and validate canonical grammar | Resolve unresolved intent |
| Model mapping | Explain candidate mapping and evidence | Apply only active, scoped mapping rules | Approve mappings requiring authorization |
| Quantity conversion | Identify possible conversion basis | Decimal calculation and conservation checks | Confirm unknown packaging/design basis |
| Engineering review | Explain conflicts and retrieve cited evidence | Apply configured checks | Approve design/project decisions |
| Validation | Diagnose findings | Validators decide machine-checkable predicates | Resolve HOLD cases |
| Release | No authority | Release Gate decides from evidence | Explicit override only where policy permits |

AI is advisory for all changes to model, quantity, unit, colour allocation, conductor role, project scope and source lineage.

## 4. End-to-end workflow

The production workflow consists of eight stages. Each stage has a typed input, output and failure policy.

### Stage 1 — Ingestion and batch registration

Inputs: image, PDF, spreadsheet, CSV or text.

Output: Batch Manifest and immutable source objects.

Required fields:
- batch_id
- source_id
- source_type
- source_sha256
- received_at
- original_filename (when available)
- page/sheet/range metadata
- batch_scope
- ingestion_status

Rules:
- Store source bytes outside public repositories when they contain customer/project-identifying data.
- Store hashes and anonymized references in the repository.
- Preserve page, sheet, cell, bounding-box or text-offset coordinates where available.
- Default batch_scope is CURRENT_BATCH.
- Cross-batch operations require an explicit operation declaration and source batch IDs.

Failure: unreadable file, hash failure or missing source reference => BLOCK ingestion. Ambiguous batch scope => HOLD.

### Stage 2 — AI perception and semantic interpretation

AI extracts candidate rows and fields. It must preserve both raw OCR and interpreted values.

Critical fields include model, voltage, core count, cross-section, quantity, unit, product family, colour/remark and source position.

Confidence is field-level, not only row-level. Confidence values are advisory signals and cannot override deterministic validation or evidence conflicts.

Output: Interpretation Candidate. Low confidence or disagreement between extraction passes on a critical field => HOLD for confirmation. Do not silently choose the more convenient interpretation.

### Stage 3 — Canonical data model

All input formats are converted into the Canonical AST contract in Section 5.

Raw and derived fields must be distinct:
- raw_model is never overwritten.
- parsed_model is a parser result.
- proposed_model is an unapproved interpretation or mapping.
- canonical_model is set only after applicable deterministic rules and authorization requirements are satisfied.
- original_quantity/original_unit remain immutable.
- normalized_quantity/normalized_unit and final_quantity/final_unit are derived fields with transformation lineage.

Output: Canonical Batch with row-level evidence and status.

### Stage 4 — Deterministic execution core

The execution core performs, in an explicit and recorded order:
1. Lexical normalization without changing meaning.
2. Model grammar parsing.
3. Prefix/material compatibility checks.
4. Voltage profile resolution and completeness checks.
5. Product-family and structural checks.
6. Authorized model mapping.
7. Unit normalization.
8. Quantity conversion, packaging conversion and Decimal calculation.
9. Colour/role allocation processing.
10. Aggregation by compatible canonical keys.
11. Sorting according to explicit user instruction or registered default.
12. TSV-5 serialization.

The model transformation engine and quantity transformation engine are separate services and separate ledgers. A model mapping must never implicitly change quantity. A quantity factor must never be inferred solely from a model mapping.

No automatic conversion may rely on an assumed packaging length unless an active rule or explicit source evidence establishes it. The existing user-confirmed 100m/roll convention is applied only within its registered product/scope conditions.

### Stage 5 — Validator Router and dependency graph

Validation has three classes:

**Global required validators** (run for every eligible batch):
- schema and parse completeness
- model grammar / unresolved token checks
- voltage completeness according to product profile and source/project overrides
- material/prefix compatibility
- unit and quantity validity
- transformation ledger integrity
- source-row coverage and lineage
- aggregation and quantity conservation
- output schema / TSV-5 shape
- rule registry/runtime version alignment

**Conditional product validators** (run only when triggered by parsed product features):
- auxiliary-core / 3+1 / 3+2 / 4+1 sizing references
- N, PE and PEN identity/function checks
- twisted-pair notation and quantity-factor checks
- conductor nominal-size registry
- wire roll and packaging checks
- colour, phase, neutral and protective-conductor allocation
- armour, shielding, voltage or other product-family checks

**Independent validators**:
- independently parse serialized output for critical model/voltage invariants
- independently reconcile source and output quantities using Decimal
- independently verify model/quantity transformation separation
- independently check source-row coverage and aggregation lineage
- independently compare critical results to adjudicated fixtures

Router requirements:
- Each validator declares validator_id, version, trigger predicate, dependencies, input contract, output finding schema and criticality.
- The run records every required validator as EXECUTED, SKIPPED_WITH_REASON, BLOCKED_BY_DEPENDENCY or ERROR.
- A required validator may not silently disappear from the run.
- A conditional validator skipped because its trigger is false must record the evaluated trigger and reason.
- Results are cached only when all declared inputs, rule hashes, validator version and configuration hashes match.
- After a patch, rerun the transitive dependency closure of affected validators; run final batch-wide invariants before release.

### Stage 6 — Issue-driven AI Expert Router

Logical experts:
- Model Expert: model ambiguity, product-family interpretation and material conflicts.
- Engineering Expert: core structure, N/PE/PEN role and engineering reference questions.
- Rule Expert: rule conflict, missing rule and scope/provenance review.
- Evidence Expert: standard, contract, drawing and project evidence retrieval.
- Audit Expert: challenge a proposed correction and identify unsupported assumptions.

These are role contracts, not a requirement for five separate models. A provider-neutral adapter may route several roles to one model.

Each expert receives only the minimum relevant source rows, evidence and rule context. It returns a typed diagnosis/proposal, never a direct data mutation.

Required expert response fields:
- issue_id
- diagnosis
- affected_source_row_ids
- affected_fields
- proposed_change (nullable)
- evidence_refs
- applicable_rule_ids
- confidence/rationale
- authorization_required
- unresolved_questions
- recommended_validators

No evidence or unsupported conflict => no proposed automatic correction; return HOLD recommendation.

### Stage 7 — Issue-driven Loop and patch authorization

Issue lifecycle:
NEW → TRIAGED → ROUTED → PROPOSED → AWAITING_AUTHORIZATION (when required) → PATCHED → REVALIDATING → CLOSED
Alternative terminal states: ESCALATED, REJECTED, UNRESOLVED.

Loop steps:
1. Detect finding.
2. Classify failure type and severity.
3. Resolve whether a deterministic rule is sufficient.
4. Route unresolved semantic/evidence questions to an expert.
5. Validate expert response schema and evidence references.
6. Generate a patch proposal.
7. Verify authorization, scope, before-value and allow-listed field.
8. Apply patch to derived state only.
9. Re-run affected validators and independent checks.
10. Close only when the originating finding is cleared and no new blocking finding is introduced.

Patch contract:
- patch_id
- issue_id
- source_row_id(s)
- target_field
- before_value
- after_value
- transformation_rule_id
- evidence_ref(s)
- authorization_ref
- scope
- proposer
- timestamp
- idempotency_key

Patch invariants:
- raw source fields are not patchable.
- model, quantity, unit, colour, core-role, project mapping and source lineage changes require explicit authorization unless a precise active rule explicitly permits deterministic normalization.
- before_value must equal the current derived value.
- authorization must match batch/project scope and target fields.
- patch must be idempotent and reversible.
- every patch triggers revalidation.
- AI output is not an authorization reference.

Initial loop limits (configurable, not claims of optimality):
- maximum 3 automatic proposal/revalidation cycles per issue;
- stop after one cycle with no measurable progress;
- stop on repeated identical patch proposal;
- stop on dependency failure, invalid evidence or authorization mismatch;
- batch-level final audit is mandatory even when all issue loops close.

### Stage 8 — Independent audit and release

Finding severities:
- INFO: informational, no release impact.
- WARN: caution; release only if that specific finding code has an explicit allow-with-warning policy.
- HOLD: unresolved evidence, ambiguity or required human decision; no formal TSV release.
- BLOCK: deterministic violation, integrity failure or unauthorized mutation; no formal TSV release.

PASS is a validator result, not a finding severity.

Release statuses:
- RELEASED: all required gates pass, no unresolved HOLD/BLOCK, no disallowed WARN.
- RELEASED_WITH_WARNINGS: only explicitly allow-listed WARN findings remain; warnings are attached to the release artifact.
- HOLD: one or more unresolved HOLD findings or missing required evidence.
- BLOCKED: one or more BLOCK findings, failed required validator, broken lineage, unauthorized patch or quantity non-conservation.

The gate must evaluate severity and finding policy; it must not treat every non-empty finding list identically.

Release artifacts:
- TSV-5 output (exactly five columns)
- machine-readable audit JSON
- human-readable findings report
- source-to-output lineage
- run manifest with commit, rule hash and validator versions
- SHA-256 hashes for source and output artifacts

No formal TSV is emitted for HOLD or BLOCKED.

## 5. Canonical AST — initial contract

The exact JSON Schema is to be implemented in Phase 1. The following logical contract is frozen now.

### 5.1 Batch
- batch_id: string
- batch_scope: CURRENT_BATCH | EXPLICIT_MERGE
- source_refs: list
- created_at: timestamp
- user_operation: NEW | APPEND | MERGE | COMPARE | UPDATE
- operation_authorization_ref: nullable
- rule_registry_version/hash
- pipeline_version

### 5.2 Source row
- source_row_id: stable ID unique within batch
- source_id
- source_locator: page, sheet/cell, row number, bounding box or text span
- raw_text
- raw_model
- raw_quantity
- raw_unit
- raw_remarks
- raw_record_hash

### 5.3 Parsed and derived fields
- parsed_product_family
- parsed_prefix
- parsed_product_code
- parsed_voltage
- parsed_core_structure
- parsed_conductor_sizes
- parsed_shielding/armour
- parsed_colour_roles
- parsed_remarks
- field_confidence map
- parse_status
- proposed_model
- canonical_model
- canonicalization_rule_ids
- model_authorization_ref
- original_quantity
- original_unit
- normalized_quantity
- normalized_unit
- final_quantity
- final_unit
- quantity_basis
- quantity_transformation_ids
- remarks_normalized
- row_status

### 5.4 Evidence and validation
- evidence_refs
- findings
- validator_execution_records
- patch_refs
- source_lineage
- created_by (OCR, model, deterministic rule, user)
- reviewed_by / adjudication_ref

Null means unknown, not zero, not default and not permission to infer.

## 6. Rule Registry and engineering-reference governance

Each rule must declare:
- rule_id, name, version and status
- domain and product-family scope
- provenance/source_type
- source reference and exact clause/page when applicable
- applicability predicate
- condition and deterministic constraint
- severity and release policy
- precedence/conflict policy
- effective date/version
- runtime validator and independent validator
- positive, negative, boundary and adversarial test references
- approval and change history

Provenance classes:
- STANDARD_VERIFIED
- USER_CONFIRMED
- PROJECT_MAPPING
- ENGINEERING_REFERENCE
- SYSTEM_INVARIANT
- PROVISIONAL
- BLOCKED

A user-provided common pairing table must not be represented as a national-standard mandatory requirement. In particular:
- Conductor Nominal Size Registry governs recognized nominal conductor sizes.
- Auxiliary Core Sizing Registry records common auxiliary-core pairings and their evidence/provenance.
- The auxiliary pairing registry is not, by itself, a statutory compliance table.
- Any HOLD triggered by a reference table must be described as an internal evidence/design-review gate unless a separate authoritative requirement establishes a regulatory violation.

Conflicts are resolved by applicability, source authority, scope and explicit precedence—not by blindly applying a single global ranking. Unresolved conflict => HOLD.

## 7. Dual-version comparison: V30.1 baseline vs V31 candidate

V30.1 is the immutable comparison baseline. V31 runs in shadow mode until acceptance.

For every eligible historical batch:
1. Pin the exact V30.1 commit/tag and runtime dependencies.
2. Preserve source file hash, source row IDs and batch scope.
3. Run V30.1 and V31 on the same source snapshot.
4. Use equivalent, explicitly versioned rule inputs where semantically comparable; record intentional rule differences separately.
5. Compare row-level model, voltage, structure, unit, quantity, remarks, source lineage, findings and release status.
6. Compare against human-adjudicated expected results where available.
7. Classify every difference as V31 improvement, V31 regression, intentional policy change, unresolved/ambiguous or unscorable.
8. Never count an unadjudicated historical assistant output as ground truth.
9. Keep raw customer-identifying files outside the public repository; commit anonymized fixtures and hashes only where permitted.

Required metrics:
- exact model match
- voltage/profile exact match
- core-structure and conductor-size match
- unit exact match
- quantity exact match (Decimal)
- source-row coverage and lineage
- transformation correctness
- critical false-release rate
- false-HOLD rate
- WARN/HOLD/BLOCK distribution
- required-validator execution coverage
- human adjudication rate

Acceptance gates:
- no known critical BLOCK/HOLD Golden case may be released by V31;
- no unauthorized model or quantity transformation;
- no loss, duplication or unexplained quantity change in source-to-output reconciliation;
- every required validator has an execution record;
- V31 must not regress on adjudicated critical cases relative to V30.1;
- every intentional behavior change has an approved ADR and a corresponding test;
- all unit, integration, Golden, adversarial and release-gate tests pass;
- V31 shadow report is reproducible from pinned commits, rules and inputs.

No overall accuracy percentage is claimed until the adjudicated corpus is sufficiently diverse and a held-out batch-level evaluation set exists.

## 8. Implementation phases and module gates

### Phase 0 — Architecture freeze
Deliver: this specification, ADR process, interface inventory, baseline inventory and acceptance matrix.
Gate: no unresolved architectural ambiguity affecting data integrity, authorization or release.

### Phase 1 — Data contracts and execution core
Deliver: JSON Schemas, Canonical AST, batch manifest, provenance store, model transformation ledger, quantity transformation ledger and deterministic adapters.
Gate: schema tests, Decimal/property tests, round-trip lineage tests and V30.1 compatibility fixtures.

### Phase 2 — Validator Router and independent audit
Deliver: validator registry, dependency graph, trigger evaluation, execution manifest, result cache and independent validators.
Gate: required-validator coverage, conditional skip reason coverage, mutation tests and no silent validator omission.

### Phase 3 — Issue Loop and expert adapters
Deliver: typed Expert API, issue lifecycle, patch proposal schema, authorization service, bounded loop and revalidation scheduler.
Gate: no unauthorized patch test, idempotency/replay test, no-progress stop test, evidence conflict HOLD test and expert-output schema tests.

### Phase 4 — Release and observability
Deliver: severity-aware Release Gate, TSV-5 serializer, audit JSON, findings report, hashes and run manifest.
Gate: no TSV on HOLD/BLOCKED, warning allowlist tests, reproducible run test and release artifact integrity tests.

### Phase 5 — Historical dual-run and accuracy evaluation
Deliver: V30.1/V31 replay harness, anonymized historical fixture set, adjudication ledger, difference report and metrics.
Gate: all critical Golden acceptance criteria in Section 7; unresolved cases remain explicitly unscored.

### Phase 6 — Controlled cutover
V31 becomes the default only after owner approval of the dual-run report, all release gates pass and rollback to V30.1 is tested.

## 9. Test strategy

Every rule and validator should have:
- positive cases
- negative cases
- boundary cases
- adversarial/ambiguous cases
- regression case IDs
- mutation tests for critical predicates

Test layers:
- unit
- integration
- property-based invariants
- Golden end-to-end replay
- adversarial
- mutation
- deterministic reproducibility
- performance/cost (secondary to correctness)

A passing test suite proves only the tested behavior. It does not prove complete standards coverage or generalization to unseen source formats.

## 10. Security, privacy and operational controls

- No raw customer chat exports or identifiable project files in a public repository.
- Use anonymized fixtures and source hashes.
- Expert adapters receive least-privilege, minimum necessary context.
- Secrets and provider credentials stay outside source code and logs.
- Every external evidence reference records source, version, retrieval time and scope.
- Human authorization is explicit, scoped and auditable.
- Rollback preserves the last accepted release and never mutates original source.
- All production changes are idempotent and replayable.

## 11. Architecture freeze and change control

This specification is frozen as version 0.1.0 for implementation planning.

Any change to the following requires an ADR:
- canonical data contracts
- raw/derived data boundary
- model/quantity transformation separation
- rule precedence and provenance semantics
- validator required/conditional policy
- patch authorization
- Loop stop conditions
- severity and release policy
- dual-run evaluation and acceptance criteria

Each ADR must include:
1. context and problem
2. options considered
3. decision
4. consequences and migration impact
5. affected schemas/rules/modules
6. tests and evidence
7. approval status

A change is not effective until its ADR is approved, specification version is incremented and corresponding tests are merged. Emergency changes must still be recorded retrospectively before release.

## 12. Known baseline limitations to carry forward

The V30.1 repository's own documentation and fixtures identify these limitations:
- V30.1's iterative roles are deterministic interfaces, not five/seven independent AI expert agents; no LLM planner/provider is connected in the current loop.
- The current Refiner only accepts the allow-listed reviewed_metadata patch path.
- The current pipeline centralizes many checks in _validation_findings; it is not yet the dependency-aware dynamic router specified here.
- Current pipeline performs validation work again while building its final validation report; result reuse should be designed and tested.
- The Golden corpus currently documents one adjudicated image case with 17 source rows and 10 expected output rows. This is not a statistically representative accuracy benchmark.
- 158 lexical cable-related candidates and 38 high-priority correction candidates in the September export remain unreviewed; they are candidates, not Gold labels.
- The inspected September export contains 787 message objects (379 user, 408 assistant), while a prior replay report recorded 793 (385 user, 408 assistant); this six-message discrepancy remains unresolved.
- The October source export was not retrieved; a different-scope October file must not be substituted.
- Existing beta2 known-findings tests characterize historical behavior; a passing characterization test can mean the old defect was reproduced, not that the behavior is acceptable.
- Golden integrity audit currently validates manifest/source linkage and Decimal totals; it is not yet a complete row-by-row V30.1/V31 replay comparator.
- No production-ready or statistically validated accuracy claim is made for V30.1 or V31.

These limitations are explicit implementation and data-acquisition work items, not reasons to silently manufacture expected results.

---

## Appendix A — Definition of done for the frozen specification

The specification is ready for module development when:
- the architecture direction is accepted;
- the immutable-source and batch-isolation invariants are accepted;
- canonical field contracts are approved;
- model and quantity transformations are separate;
- required and conditional validator behavior is defined;
- issue loop and patch authorization are bounded and testable;
- severity-aware release behavior is defined;
- dual-run protocol and Golden admission policy are defined;
- known V30.1 baseline limitations are recorded.

## Appendix B — Current implementation status

At the time this specification was frozen:
- This document is a design artifact only.
- No V31 runtime modules are implemented by this commit.
- V30.1 source code and release entrypoint are unchanged.
- The next implementation task is Phase 0 completion: create machine-readable schema/interface stubs and a baseline replay inventory, then begin Phase 1 only after review.
