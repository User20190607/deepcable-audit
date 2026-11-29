"""Independent cable-output validator.

Intentionally does not import the production parser/normalizer. It checks the
serialized result against explicit policy data to reduce correlated omissions.
"""
from __future__ import annotations
import re
from .rule_coverage import PREFIX_RULES, identify_family


def validate_prefixes_independently(source_rows: list[dict],
                                    output_rows: list[dict]) -> list[dict]:
    findings = []
    coverage = {x["family"]: x for x in __import__(
        "v30core.validation.rule_coverage", fromlist=["evaluate_rule_coverage"]
    ).evaluate_rule_coverage(source_rows, output_rows)["checks"]}
    for row in source_rows:
        raw = row.get("model", row.get("raw_model", ""))
        family = identify_family(raw)
        if family not in PREFIX_RULES:
            continue
        check = coverage.get(family)
        if not check or check["status"] != "PASS":
            findings.append({
                "code": "INDEPENDENT_PREFIX_AUDIT_FAILED",
                "severity": "BLOCK", "source_row_id": row.get("row_id"),
                "family": family, "raw_model": raw,
                "message": f"{family} must be emitted with WDZ- prefix",
            })
    return findings


def validate_required_structure(model: str) -> list[dict]:
    """Check explicit pair notation for RYSP/RYYSP output without production parser."""
    text = str(model or "").upper().replace("*", "×").replace("X", "×")
    family = identify_family(text)
    if family in {"RYSP", "RYYSP"}:
        # Required output grammar: ... 1×2×section (optionally after voltage token).
        if not re.search(r"\b1×2×\d+(?:\.\d+)?$", text):
            return [{"code": "PAIR_STRUCTURE_NOT_CANONICAL", "severity": "BLOCK",
                     "model": model, "message": "RYSP/RYYSP requires 1×2×截面"}]
    return []
