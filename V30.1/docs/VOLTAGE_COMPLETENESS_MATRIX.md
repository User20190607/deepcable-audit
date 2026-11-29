# V30.1 Mandatory Voltage Completeness Matrix

Version: V30.1-VOLTAGE-1.0

## Purpose

Every recognized product family must have an explicit rated-voltage rule. Missing voltage, a voltage inconsistent with an approved rule, or missing rule evidence is a release-gate finding. The system must not infer a voltage from a neighboring family.

## Matrix

| Product family | Rule status | Approved voltage | Scope / evidence | Gate |
|---|---|---|---|---|
| BYJ | ACTIVE | 450/750V | Existing V30.1 BYJ rule; product-standard scope must be verified before production freeze | Missing/mismatch BLOCK |
| RYJSP | ACTIVE | 300/300V | Exact user-confirmed RS485 project mapping only | Exact project mapping only |
| RYJS | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |
| RYS | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |
| RY | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |
| RYY | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |
| RYSP | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |
| RYYP | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |
| RYYSP | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |
| RYJY | UNRESOLVED | — | Product-standard evidence not yet registered | HOLD |

## Mandatory finding codes

- VOLTAGE_MISSING: recognized family has no rated voltage in output.
- VOLTAGE_MISMATCH: voltage token differs from approved family rule.
- VOLTAGE_EVIDENCE_MISSING: family has no approved voltage rule/evidence.

## Execution requirements

1. Run after deterministic normalization and before aggregation release.
2. Run again as an independent validator over serialized output.
3. Include findings in the Iterative Agent Loop; unresolved findings prevent release.
4. Preserve family, model, actual voltage, allowed values, rule status and evidence in audit output.
5. Do not copy a voltage from a related family or assume all flexible cables share one voltage.
6. Add a matrix entry only with provenance: USER_CONFIRMED, STANDARD_VERIFIED or PROJECT_MAPPING with explicit scope.
7. A project mapping must not silently become a global family rule.

## Current limitation

This is a fail-closed initial matrix, not a complete voltage standard database. Families marked UNRESOLVED deliberately HOLD until the applicable current product standard or project technical document is registered. BYJ's 450/750V entry also requires final product-standard scope verification before production freeze.
