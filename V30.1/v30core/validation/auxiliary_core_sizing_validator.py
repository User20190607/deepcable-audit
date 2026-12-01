"""Deterministic advisory comparison against common auxiliary-core pairings.

The source table is user-supplied common practice, not a national-standard
mandatory table. Below-reference values HOLD for design evidence review; above-reference values WARN. Neither is a statutory compliance determination.
"""
from __future__ import annotations
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

RULES = {
    "CABLE-AUX-SIZING-REFERENCE-001": {
        "rule_id":"CABLE-AUX-SIZING-REFERENCE-001",
        "kind":"COMMON_AUXILIARY_CORE_PAIRING_REFERENCE",
        "status":"active",
    }
}
_TAIL = re.compile(r"(?P<n1>\d+)\s*[×xX*]\s*(?P<s1>\d+(?:\.\d+)?)\s*\+\s*(?P<n2>\d+)\s*[×xX*]\s*(?P<s2>\d+(?:\.\d+)?)\s*$")


def _d(v):
    try:
        x=Decimal(str(v)); return x if x.is_finite() else None
    except (InvalidOperation,ValueError,TypeError):
        return None


def _load(path=None):
    p=Path(path) if path else Path(__file__).resolve().parents[1]/"rules"/"auxiliary_core_sizing_registry.json"
    return json.loads(p.read_text(encoding="utf-8"))


def validate_auxiliary_core_sizing(rows, registry_path=None):
    registry=_load(registry_path)
    table={_d(x["main_section_mm2"]):_d(x["auxiliary_section_each_mm2"]) for x in registry["entries"]}
    findings=[]; checks=[]
    for row in rows:
        model=str(row.get("model",""))
        m=_TAIL.search(model)
        if not m: continue
        n1,n2=int(m.group("n1")),int(m.group("n2"))
        main,actual=_d(m.group("s1")),_d(m.group("s2"))
        source_ids=list(row.get("source_row_ids",[]))
        shape={(3,1):"3+1",(3,2):"3+2",(4,1):"4+1"}.get((n1,n2))
        if shape is None:
            findings.append({"rule_id":"CABLE-AUX-SIZING-REFERENCE-001","code":"AUX_REFERENCE_STRUCTURE_UNSUPPORTED","severity":"HOLD","model":model,"source_row_ids":source_ids})
            continue
        expected=table.get(main)
        if expected is None:
            findings.append({"rule_id":"CABLE-AUX-SIZING-REFERENCE-001","code":"AUX_REFERENCE_MAIN_SIZE_UNMAPPED","severity":"HOLD","model":model,"source_row_ids":source_ids,"main_section_mm2":str(main)})
            continue
        status="REFERENCE_MATCH"
        if actual < expected: status="BELOW_COMMON_REFERENCE_HOLD"
        elif actual > expected: status="ABOVE_COMMON_REFERENCE"
        check={"model":model,"source_row_ids":source_ids,"structure":shape,"main_section_mm2":str(main),"reference_auxiliary_section_each_mm2":str(expected),"actual_auxiliary_section_each_mm2":str(actual),"comparison":status,"normative_status":"NOT_A_NATIONAL_STANDARD_REQUIREMENT"}
        checks.append(check)
        if actual < expected:
            findings.append({"rule_id":"CABLE-AUX-SIZING-REFERENCE-001","code":"AUXILIARY_SIZE_BELOW_COMMON_REFERENCE_HOLD","severity":"HOLD","message":"低于用户提供的常见搭配参考，必须暂停交付并核对设计依据；这是工作流复核门禁，不等同于国家标准不合格判定，不自动改写。","registry_id":registry["registry_id"],**check})
        elif actual > expected:
            findings.append({"rule_id":"CABLE-AUX-SIZING-REFERENCE-001","code":"AUXILIARY_SIZE_ABOVE_COMMON_REFERENCE_WARN","severity":"WARN","message":"高于用户提供的常见搭配参考，提示设计复核，不自动改写。","registry_id":registry["registry_id"],**check})
    status = "HOLD" if any(x.get("severity") == "HOLD" for x in findings) else ("WARN" if findings else "PASS")
    return {"status":status,"registry_id":registry["registry_id"],"registry_version":registry["version"],"source_status":registry["source_status"],"checks":checks,"findings":findings}


if __name__ == "__main__":
    print(json.dumps(validate_auxiliary_core_sizing([]), ensure_ascii=False, indent=2))
