"""Deterministic membership checks for configured nominal conductor sizes.

The configured set is provisional until edition and conductor-class applicability
are cross-walked against the current applicable product/national standard.
"""
from __future__ import annotations
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

RULES = {
    "CABLE-NOMINAL-SIZE-001": {
        "rule_id": "CABLE-NOMINAL-SIZE-001",
        "kind": "NOMINAL_SIZE_MEMBERSHIP",
        "status": "active",
    }
}
_COMPONENT = re.compile(r"(?P<count>\\d+)\\s*[×xX*]\\s*(?P<size>\\d+(?:\\.\\d+)?)")


def _registry(path=None):
    p = Path(path) if path else Path(__file__).resolve().parents[1] / "rules" / "conductor_nominal_size_registry.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    return data


def _decimal(text):
    try:
        d = Decimal(str(text))
        return d if d.is_finite() and d > 0 else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_conductor_nominal_sizes(rows, registry_path=None):
    registry = _registry(registry_path)
    allowed = {_decimal(x) for x in registry["values_mm2"]}
    allowed.discard(None)
    findings, checks = [], []
    for row in rows:
        model = str(row.get("model", ""))
        source_ids = list(row.get("source_row_ids", []))
        matches = list(_COMPONENT.finditer(model))
        # A cable model without a parseable core-section expression is not silently passed.
        if not matches:
            if any(ch in model for ch in "×xX*"):
                findings.append({"rule_id":"CABLE-NOMINAL-SIZE-001","code":"NOMINAL_SIZE_PARSE_UNRESOLVED","severity":"HOLD","model":model,"source_row_ids":source_ids})
            continue
        for match in matches:
            size = _decimal(match.group("size"))
            if size is None:
                findings.append({"rule_id":"CABLE-NOMINAL-SIZE-001","code":"NOMINAL_SIZE_INVALID","severity":"HOLD","model":model,"source_row_ids":source_ids,"raw_size":match.group("size")})
                continue
            item = {"model":model,"source_row_ids":source_ids,"core_count":int(match.group("count")),"section_mm2":str(size)}
            if size not in allowed:
                findings.append({"rule_id":"CABLE-NOMINAL-SIZE-001","code":"NOMINAL_SIZE_NOT_IN_PROVISIONAL_REGISTRY","severity":"HOLD",**item,"registry_id":registry["registry_id"],"evidence_status":registry["evidence_status"],"message":"截面不在当前暂定标称截面参考集合中；需核对导体类别及适用标准，不直接判定违法或自动改写。"})
            else:
                checks.append({**item,"status":"REFERENCE_SET_MEMBER","evidence_status":registry["evidence_status"]})
    return {"status":"HOLD" if any(x["severity"]=="HOLD" for x in findings) else "PASS",
            "registry_id":registry["registry_id"],"registry_version":registry["version"],
            "evidence_status":registry["evidence_status"],"checks":checks,"findings":findings,
            "checked_section_count":len(checks)+len(findings)}


if __name__ == "__main__":
    print(json.dumps(validate_conductor_nominal_sizes([]), ensure_ascii=False, indent=2))
