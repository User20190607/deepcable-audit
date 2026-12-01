"""Independent N/PE/PEN auxiliary-core audit.

This module intentionally duplicates the reference table and parsing logic;
it does not import or call auxiliary_section_validator.
"""
from __future__ import annotations
import re
from decimal import Decimal, InvalidOperation

_REFERENCE = {
    Decimal("2.5"): Decimal("1.5"), Decimal("4"): Decimal("2.5"),
    Decimal("6"): Decimal("4"), Decimal("10"): Decimal("6"),
    Decimal("16"): Decimal("10"), Decimal("25"): Decimal("16"),
    Decimal("35"): Decimal("16"), Decimal("50"): Decimal("25"),
    Decimal("70"): Decimal("35"), Decimal("95"): Decimal("50"),
    Decimal("120"): Decimal("70"), Decimal("150"): Decimal("70"),
    Decimal("185"): Decimal("95"), Decimal("240"): Decimal("120"),
    Decimal("300"): Decimal("150"), Decimal("400"): Decimal("185"),
}
_MODEL_END = re.compile(
    r"(?P<a>\d+)\s*[×xX*]\s*(?P<b>\d+(?:\.\d+)?)"
    r"\s*\+\s*(?P<c>\d+)\s*[×xX*]\s*(?P<d>\d+(?:\.\d+)?)\s*$"
)


def _d(value):
    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def _parse(model):
    match = _MODEL_END.search(str(model or "").strip())
    if not match:
        return None
    main_count, aux_count = int(match.group("a")), int(match.group("c"))
    main_size, aux_size = _d(match.group("b")), _d(match.group("d"))
    if main_size is None or aux_size is None:
        return {"error": "INDEPENDENT_AUX_PARSE_INVALID"}
    shape = {(3, 1): "3+1", (3, 2): "3+2", (4, 1): "4+1"}.get(
        (main_count, aux_count), "UNSUPPORTED")
    return {"main_count": main_count, "aux_count": aux_count,
            "main_size": main_size, "aux_size": aux_size, "shape": shape}


def _roles(row, role_overrides):
    values = row.get("auxiliary_conductor_roles") or row.get("conductor_roles")
    if values:
        return [str(x).upper() for x in values]
    source_names = {str(x.get("raw_model", "")).strip()
                    for x in row.get("source_rows", []) if isinstance(x, dict)}
    for item in role_overrides or []:
        if item.get("authorization_ref") and (
            item.get("target_model") == row.get("model") or
            item.get("source_model") in source_names
        ):
            values = item.get("roles") or item.get("auxiliary_conductor_roles")
            if values:
                return [str(x).upper() for x in values]
    return None


def audit_auxiliary_sections_independently(rows, role_overrides=None):
    results = []
    for row in rows:
        model = str(row.get("model", ""))
        parsed = _parse(model)
        if parsed is None:
            continue
        item = {"model": model, "source_row_ids": list(row.get("source_row_ids", []))}
        if parsed.get("error"):
            results.append({**item, "code": parsed["error"], "severity": "HOLD"})
            continue
        if parsed["shape"] == "UNSUPPORTED":
            results.append({**item, "code": "INDEPENDENT_AUX_STRUCTURE_UNSUPPORTED",
                            "severity": "HOLD"})
            continue
        target = _REFERENCE.get(parsed["main_size"])
        if target is None:
            results.append({**item, "code": "INDEPENDENT_AUX_MAIN_SIZE_UNMAPPED",
                            "severity": "HOLD",
                            "main_section": str(parsed["main_size"])})
            continue
        actual = parsed["aux_size"]
        roles = _roles(row, role_overrides)
        common = {"structure": parsed["shape"], "main_section": str(parsed["main_size"]),
                  "required_auxiliary_section_each": str(target),
                  "actual_auxiliary_section_each": str(actual),
                  "auxiliary_core_count": parsed["aux_count"], "roles": roles}
        if actual < target:
            results.append({**item, **common, "code": "INDEPENDENT_AUX_SECTION_BELOW_COMMON_REFERENCE",
                            "severity": "HOLD"})
        elif actual > target:
            results.append({**item, **common, "code": "INDEPENDENT_AUX_SECTION_OVERSIZED",
                            "severity": "WARN"})
        if parsed["shape"] == "3+2":
            if roles is None:
                results.append({**item, "code": "INDEPENDENT_AUX_FUNCTION_UNCONFIRMED",
                                "severity": "HOLD"})
            elif sorted(roles) != ["N", "PE"]:
                results.append({**item, "code": "INDEPENDENT_AUX_FUNCTION_INVALID",
                                "severity": "HOLD", "roles": roles})
        if roles and "PEN" in roles:
            results.append({**item, "code": "INDEPENDENT_PEN_CRITERIA_NOT_CONFIGURED",
                            "severity": "HOLD"})
    return results
