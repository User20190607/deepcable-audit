# V30.1 PEN / N / PE Auxiliary Section Audit

## Prompt rule

See `prompts/V30.1_MASTER_PROMPT_PEN_N_PE.md`. The prompt explicitly distinguishes a true combined PEN conductor from two separate conductors N and PE. It defines the user's confirmed auxiliary section table as an engineering validation rule, not verbatim national-standard text.

## Canonical rules

- `CABLE-AUX-SECTION-TABLE-001`: 3+1 / 3+2 / 4+1 auxiliary conductor section table.
- `CABLE-PEN-IDENTITY-001`: distinguish PEN from separate N and PE; do not apply the N/PE table to true PEN.

## Deterministic implementation

- `v30core.validation.auxiliary_section_validator` uses Decimal and the explicit user-confirmed table.
- Each auxiliary core is checked separately. No summing of auxiliary cross-sections.
- Undersized: BLOCK. Equal: PASS. Oversized: WARN and design review; no automatic correction.
- Main section not listed: HOLD; no interpolation or extrapolation.
- A 3+2 cable without explicit N and PE role evidence: HOLD.
- A true PEN case without dedicated PEN technical criteria: HOLD (`PEN_CRITERIA_NOT_CONFIGURED`).

## Independent implementation

`v30core.validation.auxiliary_section_independent_validator` independently duplicates the table and parser. It does not import or call the deterministic validator.

## Golden regression vectors

`datasets/golden/regression/auxiliary_section_pen_npe.json` contains six reviewed vectors covering PASS, undersized BLOCK, oversized WARN, unlisted main section HOLD, unknown 3+2 roles HOLD, and true PEN HOLD. The regression test runs every vector against both implementations.

## Release integration

The iterative release pipeline runs both validators. BLOCK and HOLD findings suppress TSV-5 publication. WARN findings remain visible in the audit report and do not silently rewrite the model or block publication under the current policy. The Golden Dataset integrity gate checks that the regression file exists and covers all four statuses.

## Technical boundary

The user-provided table is the current V30.1 engineering rule. It is not represented as a verbatim IEC/GB clause. True PEN compliance requires a separate evidence-backed rule set based on the applicable current standards, earthing system, design documents and project requirements. Until that rule set is verified and registered, PEN remains HOLD.

## Related model/quantity conversion rules

Four-core twisted-pair conversion is deliberately handled by two separate rules, not by the PEN/N/PE auxiliary section validator. See `docs/TWISTED_PAIR_RULE_SEPARATION.md` and the mandatory prompt section G. The model rule emits `2×S`; the quantity rule multiplies the source engineering quantity by 2. Neither rule is allowed to encode the quantity multiplier as `2×2×S`.
