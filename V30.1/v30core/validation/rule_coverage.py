"""Rule coverage matrix for user-confirmed cable prefix requirements.

This module is deliberately data-driven: every applicable family must be
represented in the matrix and checked, even if an earlier validator missed it.
"""
from __future__ import annotations

PREFIX_RULES = {
    "RYY": {"rule_id": "PREFIX-WDZ-RYY", "required_prefix": "WDZ-"},
    "RYS": {"rule_id": "PREFIX-WDZ-RYS", "required_prefix": "WDZ-"},
    "RYSP": {"rule_id": "PREFIX-WDZ-RYSP", "required_prefix": "WDZ-"},
    "RYYP": {"rule_id": "PREFIX-WDZ-RYYP", "required_prefix": "WDZ-"},
    "RYYSP": {"rule_id": "PREFIX-WDZ-RYYSP", "required_prefix": "WDZ-"},
    "YJY": {"rule_id": "PREFIX-WDZ-YJY", "required_prefix": "SOURCE_GRADE_PRESERVING_WDZ"},
}
MODEL_MAPPING_RULES = {
    "WDZ-CONTROL-KYJV-MATERIAL-EXCLUSION": {"rule_id":"CONTROL-CABLE-MATERIAL-EXCLUSION-MAPPING","source_prefix_pattern":"WDZ[ABCD]?N?","trigger":"material_exclusion_or_explicit_material_description","scope":"control_cable_only"},
    "YJE-TO-YJY": {"rule_id": "MODEL-MAP-YJE-TO-YJY", "source_product": "YJE", "target_product": "YJY", "scope": "power_cable_only"},
    "WDZ-YJV-TO-YJY": {
        "rule_id": "MODEL-MAP-WDZ-YJV-TO-YJY",
        "source_prefixes": ("WDZ", "WDZA", "WDZN", "WDZAN", "WDZB"),
        "source_product": "YJV",
        "target_product": "YJY",
        "scope": "power_cable_only",
    }
}

FAMILY_PATTERN_ORDER = tuple(sorted(PREFIX_RULES, key=len, reverse=True))


def required_prefix_for_yjy(model: str) -> str | None:
    """Return the user-confirmed WDZ prefix while preserving an existing grade."""
    import re
    text = str(model or "").strip().upper().replace("*", "×").replace("X", "×")
    match = re.match(r"^(?:(?P<prefix>[A-Z0-9]+)-)?YJY", text)
    if not match:
        return None
    prefix = match.group("prefix") or ""
    if prefix.startswith(("WDZ", "WDU")):
        return prefix + "-"
    return {"": "WDZ-", "N": "WDZN-", "ZA": "WDZA-", "ZAN": "WDZAN-", "ZB": "WDZB-", "ZC": "WDZC-"}.get(prefix)


def identify_family(model: str) -> str | None:
    import re
    text = str(model or "").strip().upper().replace("*", "×").replace("X", "×")
    text = re.sub(r"^(?:WDZ[A-Z0-9]*|WDU[A-Z0-9]*|N-NH|N|ZAN|ZA|ZB|ZC)-", "", text)
    for family in FAMILY_PATTERN_ORDER:
        if re.match(rf"^{family}(?=[\s\-0-9×]|$)", text):
            return family
    return None


def evaluate_rule_coverage(source_rows: list[dict], output_rows: list[dict]) -> dict:
    """Check every present governed family, not just rules encountered by a parser."""
    present = {identify_family(row.get("model", row.get("raw_model", "")))
               for row in source_rows}
    present.discard(None)
    checks = []
    for family in sorted(present):
        rule = PREFIX_RULES[family]
        if family == "YJY":
            for source in source_rows:
                raw = str(source.get("model", source.get("raw_model", "")))
                if identify_family(raw) != "YJY":
                    continue
                required = required_prefix_for_yjy(raw)
                rid = str(source.get("row_id", ""))
                matching = [row for row in output_rows if rid and rid in [str(x) for x in row.get("source_row_ids", [])]]
                compliant = bool(required and matching) and all(str(row.get("model", "")).strip().upper().startswith(required) for row in matching)
                checks.append({"rule_id": rule["rule_id"], "family": family, "source_row_id": rid,
                    "required_prefix": required, "output_rows": len(matching),
                    "status": "PASS" if compliant else "FAIL",
                    "code": None if compliant else "REQUIRED_PREFIX_MISSING"})
            continue
        matching = [row for row in output_rows if identify_family(row.get("model", "")) == family]
        compliant = bool(matching) and all(str(row.get("model", "")).strip().upper().startswith(rule["required_prefix"]) for row in matching)
        checks.append({"rule_id": rule["rule_id"], "family": family,
            "required_prefix": rule["required_prefix"], "output_rows": len(matching),
            "status": "PASS" if compliant else "FAIL",
            "code": None if compliant else "REQUIRED_PREFIX_MISSING"})
    return {
        "status": "PASS" if all(x["status"] == "PASS" for x in checks) else "BLOCK",
        "present_families": sorted(present), "checks": checks,
        "required_rule_count": len(present), "checked_rule_count": len(checks),
    }
