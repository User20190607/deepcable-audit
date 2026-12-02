# Canonical Rule Registry

The canonical machine-readable registry is `registry.json` with envelope `rulebook_id`, `version` and `rules[]`. Current version: `V30.1-CANONICAL 1.0.0`.

It contains 37 active rules: 32 voltage profiles and 5 user-confirmed WDZ prefix policies. Every record has a stable `rule_id`, provenance, scope, severity, condition, constraint, source evidence, version, test references and runtime implementation mapping.

`registry.py` provides structural validation, dependency ordering, conservative conflict detection, dependency-aware loading and SHA-256 audit hash. `validation/runtime_alignment.py` compares active registry IDs with the IDs actually declared by the production voltage and prefix validators. Missing runtime mappings, orphaned active rules, inactive runtime rules, conflicts and missing test mappings BLOCK release.

The beta2 rulebook remains archived and unchanged. Its heterogeneous legacy sections must be migrated section-by-section with explicit mapping and review; do not wrap or relabel the legacy file as a validated V30.1 registry.

Structural validity and runtime alignment do not establish standard compliance. Evidence status must be independently reviewed.


## GB/T 19666 characteristic registry

`gbt19666_characteristic_registry.json` stores the complete Table 2 and Table 3 designation whitelist, Table 1 tokens, clause 5.1.2 ordering, and separately recorded source anomalies. It is a standards reference registry, not a product-mapping authorization and not a runtime normalizer. See `../../docs/GBT_19666_2019_CHARACTERISTIC_RULES.md`.
