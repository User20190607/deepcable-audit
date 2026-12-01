"""Runtime-to-registry alignment gate.

Checks that every rule declared by the current production prefix/voltage
validators has a canonical registry record, and that no active registry record
is orphaned from those validators. This is structural drift detection, not a
semantic proof that the rule itself is technically correct.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any

from v30core.rules.registry import RuleRegistry, RulebookError
from v30core.validation.rule_coverage import PREFIX_RULES, MODEL_MAPPING_RULES
from v30core.validation.voltage_matrix import PRODUCT_RULES
from v30core.validation.auxiliary_section_validator import PEN_RULES
from v30core.validation.twisted_pair_model_rule import TWISTED_PAIR_RULES
from v30core.validation.transformation_separation_validator import SEPARATION_RULES
from v30core.validation.quantity_evidence_validator import QUANTITY_EVIDENCE_RULES
from v30core.validation.conductor_nominal_size_validator import RULES as NOMINAL_SIZE_RULES
from v30core.validation.auxiliary_core_sizing_validator import RULES as AUXILIARY_SIZING_RULES


def default_registry_path() -> Path:
    return Path(__file__).resolve().parents[1] / "rules" / "registry.json"


def audit_runtime_alignment(registry_path: str | Path | None = None) -> dict[str, Any]:
    path = Path(registry_path) if registry_path else default_registry_path()
    try:
        registry = RuleRegistry.from_file(path)
    except (OSError, ValueError, RulebookError) as exc:
        return {"status": "BLOCK", "code": "RULE_REGISTRY_INVALID",
                "errors": [str(exc)], "registry_path": str(path)}

    runtime_ids = {
        item["rule_id"] for item in PRODUCT_RULES.values()
    } | {
        item["rule_id"] for item in PREFIX_RULES.values()
    } | {
        item["rule_id"] for item in MODEL_MAPPING_RULES.values()
    } | {
        item["rule_id"] for item in PEN_RULES.values()
    } | {
        item["rule_id"] for item in TWISTED_PAIR_RULES.values()
    } | {
        item["rule_id"] for item in SEPARATION_RULES.values()
    } | {
        item["rule_id"] for item in QUANTITY_EVIDENCE_RULES.values()
    } | {
        item["rule_id"] for item in NOMINAL_SIZE_RULES.values()
    } | {
        item["rule_id"] for item in AUXILIARY_SIZING_RULES.values()
    }
    registered_ids = set(registry.rules)
    active_ids = {rid for rid, rule in registry.rules.items()
                  if rule.get("status") == "active"}
    missing = sorted(runtime_ids - registered_ids)
    orphaned = sorted(active_ids - runtime_ids)
    inactive = sorted(runtime_ids - active_ids)
    conflicts = registry.audit()["conflicts"]
    errors = []
    if missing:
        errors.append({"code": "RUNTIME_RULE_NOT_REGISTERED", "rule_ids": missing})
    if orphaned:
        errors.append({"code": "ACTIVE_REGISTRY_RULE_NOT_EXECUTED", "rule_ids": orphaned})
    if inactive:
        errors.append({"code": "RUNTIME_RULE_NOT_ACTIVE", "rule_ids": inactive})
    if conflicts:
        errors.append({"code": "RULE_REGISTRY_CONFLICT", "conflicts": conflicts})
    # Every active runtime rule must identify at least one executable test case.
    missing_tests = sorted(rid for rid in runtime_ids & active_ids
                           if not registry.rules[rid].get("tests"))
    if missing_tests:
        errors.append({"code": "RULE_TEST_MAPPING_MISSING", "rule_ids": missing_tests})

    repo_root = Path(__file__).resolve().parents[3]
    missing_test_refs = []
    test_ref_count = 0
    for rid in sorted(runtime_ids & active_ids):
        for test_ref in registry.rules[rid].get("tests", []):
            test_ref_count += 1
            if "::" not in test_ref:
                missing_test_refs.append({"rule_id": rid, "test_ref": test_ref})
                continue
            file_name, test_name = test_ref.split("::", 1)
            candidates = list((repo_root / "V30.1" / "tests").rglob(file_name))
            found = False
            for candidate in candidates:
                try:
                    source = candidate.read_text(encoding="utf-8")
                except OSError:
                    continue
                if f"def {test_name}(" in source or f"async def {test_name}(" in source:
                    found = True
                    break
            if not found:
                missing_test_refs.append({"rule_id": rid, "test_ref": test_ref})
    if missing_test_refs:
        errors.append({"code": "RULE_TEST_REFERENCE_UNRESOLVED",
                       "references": missing_test_refs})
    return {
        "status": "PASS" if not errors else "BLOCK",
        "registry": registry.audit(),
        "runtime_rule_count": len(runtime_ids),
        "registered_rule_count": len(registered_ids),
        "missing_runtime_rules": missing,
        "orphaned_active_rules": orphaned,
        "inactive_runtime_rules": inactive,
        "test_reference_count": test_ref_count,
        "missing_test_references": missing_test_refs,
        "errors": errors,
    }
