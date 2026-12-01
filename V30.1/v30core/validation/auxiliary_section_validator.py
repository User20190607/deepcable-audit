"""Deterministic Decimal audit for unequal-core LV power cable auxiliaries.

The section table is a user-confirmed V30.1 engineering rule, not a claim that
this table is verbatim national-standard text. Actual PEN sizing is deliberately
held until its dedicated standards/design criteria are configured.
"""
from __future__ import annotations
import re
from decimal import Decimal, InvalidOperation
from typing import Any

AUXILIARY_SECTION_TABLE: dict[Decimal, Decimal] = {
    Decimal("2.5"): Decimal("1.5"),
    Decimal("4"): Decimal("2.5"),
    Decimal("6"): Decimal("4"),
    Decimal("10"): Decimal("6"),
    Decimal("16"): Decimal("10"),
    Decimal("25"): Decimal("16"),
    Decimal("35"): Decimal("16"),
    Decimal("50"): Decimal("25"),
    Decimal("70"): Decimal("35"),
    Decimal("95"): Decimal("50"),
    Decimal("120"): Decimal("70"),
    Decimal("150"): Decimal("70"),
    Decimal("185"): Decimal("95"),
    Decimal("240"): Decimal("120"),
    Decimal("300"): Decimal("150"),
    Decimal("400"): Decimal("185"),
}

PEN_RULES = {
    "CABLE-AUX-SECTION-TABLE-001": {
        "rule_id": "CABLE-AUX-SECTION-TABLE-001",
        "kind": "AUXILIARY_SECTION_TABLE",
        "status": "active",
    },
    "CABLE-PEN-IDENTITY-001": {
        "rule_id": "CABLE-PEN-IDENTITY-001",
        "kind": "PEN_IDENTITY_AND_CRITERIA",
        "status": "active",
    },
}

# Parse only an explicit two-group unequal-core tail such as 3×240+2×120.
TAIL_RE = re.compile(
    r"(?P<n1>\d+)\s*[×xX*]\s*(?P<s1>\d+(?:\.\d+)?)"
    r"\s*\+\s*(?P<n2>\d+)\s*[×xX*]\s*(?P<s2>\d+(?:\.\d+)?)\s*$"
)
VOLTAGE_RE = re.compile(r"\b(?:0\.6/1\s*kV|0\.6/1kV)\b", re.I)


def _decimal(value: Any) -> Decimal | None:
    try:
        result = Decimal(str(value))
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def parse_unequal_core_model(model: str) -> dict[str, Any] | None:
    value = str(model or "").strip().replace("＊", "*")
    match = TAIL_RE.search(value)
    if not match:
        return None
    n1, n2 = int(match.group("n1")), int(match.group("n2"))
    s1, s2 = _decimal(match.group("s1")), _decimal(match.group("s2"))
    if s1 is None or s2 is None:
        return {"parse_error": "AUX_SECTION_PARSE_INVALID", "model": value}
    structure = (n1, n2)
    if structure == (3, 1):
        kind = "3+1"
    elif structure == (3, 2):
        kind = "3+2"
    elif structure == (4, 1):
        kind = "4+1"
    else:
        kind = "UNSUPPORTED"
    return {
        "model": value, "main_core_count": n1, "main_section": s1,
        "auxiliary_core_count": n2, "auxiliary_section": s2,
        "structure": kind,
    }


def _roles_for(row: dict[str, Any], role_overrides: list[dict] | None) -> list[str] | None:
    roles = row.get("auxiliary_conductor_roles") or row.get("conductor_roles")
    if roles:
        return [str(x).upper() for x in roles]
    source_models = {str(x.get("raw_model", "")).strip()
                     for x in row.get("source_rows", []) if isinstance(x, dict)}
    model = str(row.get("model", "")).strip()
    for override in role_overrides or []:
        if not override.get("authorization_ref"):
            continue
        if override.get("target_model") == model or override.get("source_model") in source_models:
            values = override.get("roles") or override.get("auxiliary_conductor_roles")
            if values:
                return [str(x).upper() for x in values]
    return None


def validate_auxiliary_sections(
    rows: list[dict],
    *,
    role_overrides: list[dict] | None = None,
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    for row in rows:
        model = str(row.get("model", ""))
        parsed = parse_unequal_core_model(model)
        if parsed is None:
            continue
        source_ids = list(row.get("source_row_ids", []))
        base = {"model": model, "source_row_ids": source_ids,
                "rule_id": "CABLE-AUX-SECTION-TABLE-001"}
        if parsed.get("parse_error"):
            findings.append({**base, "code": parsed["parse_error"], "severity": "HOLD"})
            continue
        if parsed["structure"] == "UNSUPPORTED":
            findings.append({**base, "code": "AUX_STRUCTURE_UNSUPPORTED",
                             "severity": "HOLD", "parsed": parsed})
            continue
        required = AUXILIARY_SECTION_TABLE.get(parsed["main_section"])
        if required is None:
            findings.append({**base, "code": "AUX_SECTION_MAIN_SIZE_UNMAPPED",
                             "severity": "HOLD", "main_section": str(parsed["main_section"])})
            continue
        actual = parsed["auxiliary_section"]
        roles = _roles_for(row, role_overrides)
        role_findings = []
        if parsed["structure"] == "3+2":
            if roles is None:
                role_findings.append({"code": "AUXILIARY_FUNCTION_UNCONFIRMED",
                                       "severity": "HOLD",
                                       "message": "3+2两根辅助芯的N/PE功能缺少来源或用户授权证据。"})
            elif sorted(roles) != ["N", "PE"]:
                role_findings.append({"code": "AUXILIARY_FUNCTION_INVALID",
                                       "severity": "HOLD",
                                       "roles": roles,
                                       "message": "3+2辅助芯功能必须明确为一根N和一根PE；不得标为PEN。"})
        if roles and "PEN" in roles:
            role_findings.append({"code": "PEN_CRITERIA_NOT_CONFIGURED",
                                   "severity": "HOLD",
                                   "rule_id": "CABLE-PEN-IDENTITY-001",
                                   "message": "真正PEN合一导体不适用N/PE辅助芯对照表；缺少独立PEN标准/设计判据。"})
        status = "PASS"
        size_finding = None
        if actual < required:
            status = "HOLD"
            size_finding = {**base, "code": "AUX_SECTION_BELOW_COMMON_REFERENCE", "severity": "HOLD",
                            "structure": parsed["structure"], "main_section": str(parsed["main_section"]),
                            "required_auxiliary_section": str(required),
                            "actual_auxiliary_section_each": str(actual),
                            "auxiliary_core_count": parsed["auxiliary_core_count"],
                            "roles": roles,
                            "message": "辅助芯截面低于用户提供的常见搭配参考；必须暂停交付并核对设计依据。这是工作流复核门禁，不等同于国家标准不合格判定，不自动改写。"}
        elif actual > required:
            status = "WARN"
            size_finding = {**base, "code": "AUX_SECTION_OVERSIZED", "severity": "WARN",
                            "structure": parsed["structure"], "main_section": str(parsed["main_section"]),
                            "required_auxiliary_section": str(required),
                            "actual_auxiliary_section_each": str(actual),
                            "auxiliary_core_count": parsed["auxiliary_core_count"],
                            "roles": roles,
                            "message": "辅助芯截面大于对照表要求；提示设计复核，不自动判不合格或降档。"}
        check = {**base, "structure": parsed["structure"],
                 "main_section": str(parsed["main_section"]),
                 "required_auxiliary_section_each": str(required),
                 "actual_auxiliary_section_each": str(actual),
                 "auxiliary_core_count": parsed["auxiliary_core_count"],
                 "roles": roles, "size_status": status,
                 "role_status": "HOLD" if role_findings else ("CONFIRMED" if roles else "NOT_REQUIRED")}
        checks.append(check)
        if size_finding:
            findings.append(size_finding)
        findings.extend({**base, **x} for x in role_findings)
    if any(x["severity"] == "BLOCK" for x in findings):
        status = "BLOCK"
    elif any(x["severity"] == "HOLD" for x in findings):
        status = "HOLD"
    elif any(x["severity"] == "WARN" for x in findings):
        status = "WARN"
    else:
        status = "PASS"
    return {"status": status, "checks": checks, "findings": findings,
            "checked_count": len(checks), "table_version": "V30.1-AUX-SECTION-1.2-REVIEW-GATE"}
