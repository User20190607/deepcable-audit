"""Expand explicitly recognized YJV 3+1+1 composite cable notation."""
from __future__ import annotations
import re
from collections import OrderedDict
from decimal import Decimal, InvalidOperation
from typing import Any

RULE_ID = "CABLE-COMPOSITE-TO-SINGLE-CORE-001"
_YJV_TOKEN = re.compile(r"(?<![A-Z0-9])YJV(?![A-Z0-9])", re.I)

def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")

def _parse_311(spec: str):
    value = re.sub(r"(?:mm²|mm2|平方)$", "", spec.strip(), flags=re.I)
    value = value.replace("＊", "*").replace("X", "×").replace("x", "×")
    parts = value.split("+")
    if len(parts) != 3:
        return None
    parsed = []
    try:
        for part in parts:
            match = re.fullmatch(r"\s*(?:(\d+)\s*[×*]\s*)?(\d+(?:\.\d+)?)\s*", part)
            if match is None:
                return None
            count = int(match.group(1)) if match.group(1) else 1
            section = Decimal(match.group(2))
            if count <= 0 or not section.is_finite() or section <= 0:
                return None
            parsed.append((count, section))
    except (InvalidOperation, ValueError):
        return None
    return parsed if [x[0] for x in parsed] == [3, 1, 1] else None

def expand_composite_cable_to_single_cores(row: dict[str, Any]):
    model = str(row.get("model", "")).strip()
    if not model or row.get("family") not in (None, "POWER", "YJV"):
        return [row], []
    if " " not in model:
        return [row], []
    head, spec = model.rsplit(None, 1)
    if _YJV_TOKEN.search(head) is None:
        return [row], []
    parsed = _parse_311(spec)
    if parsed is None:
        compact = spec.replace("＊", "*").replace("X", "×").replace("x", "×")
        if compact.count("+") == 2 and re.match(r"^\s*3\s*[×*]", compact):
            return [], [{"code":"COMPOSITE_CABLE_311_STRUCTURE_UNRESOLVED","severity":"HOLD","row_id":row.get("row_id"),"model":model}]
        return [row], []
    unit = str(row.get("unit", "")).strip()
    if unit != "m":
        return [], [{"code":"COMPOSITE_CABLE_LENGTH_UNIT_REQUIRED","severity":"HOLD","row_id":row.get("row_id"),"unit":unit}]
    try:
        route_length = Decimal(str(row.get("quantity")))
    except (InvalidOperation, ValueError, TypeError):
        route_length = Decimal("NaN")
    if not route_length.is_finite() or route_length < 0:
        return [], [{"code":"COMPOSITE_CABLE_ROUTE_LENGTH_INVALID","severity":"HOLD","row_id":row.get("row_id")}]
    counts: OrderedDict[str, int] = OrderedDict()
    for count, section in parsed:
        key = _fmt(section)
        counts[key] = counts.get(key, 0) + count
    outputs = []
    for section, count in counts.items():
        quantity = route_length * Decimal(count)
        item = dict(row)
        item["model"] = f"{head} 1×{section}"
        item["quantity"] = quantity
        item["section_values"] = [section]
        event = {"rule_id":RULE_ID,"applied":True,"source_expression":spec,"source_route_length":format(route_length,"f"),"source_core_count":count,"single_core_section":section,"quantity_multiplier":count,"expanded_quantity":format(quantity,"f")}
        item["composite_cable_expansion"] = event
        item["rule_trace"] = list(row.get("rule_trace", [])) + [event]
        outputs.append(item)
    return outputs, []
