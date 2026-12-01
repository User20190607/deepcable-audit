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
}
FAMILY_PATTERN_ORDER = tuple(sorted(PREFIX_RULES, key=len, reverse=True))


def identify_family(model: str) -> str | None:
    import re
    text = str(model or "").strip().upper().replace("*", "×").replace("X", "×")
    text = re.sub(r"^WDZ-", "", text)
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
        matching = [row for row in output_rows
                    if identify_family(row.get("model", "")) == family]
        compliant = bool(matching) and all(
            str(row.get("model", "")).strip().upper().startswith(rule["required_prefix"])
            for row in matching
        )
        checks.append({
            "rule_id": rule["rule_id"], "family": family,
            "required_prefix": rule["required_prefix"],
            "output_rows": len(matching), "status": "PASS" if compliant else "FAIL",
            "code": None if compliant else "REQUIRED_PREFIX_MISSING",
        })
    return {
        "status": "PASS" if all(x["status"] == "PASS" for x in checks) else "BLOCK",
        "present_families": sorted(present), "checks": checks,
        "required_rule_count": len(present), "checked_rule_count": len(checks),
    }
