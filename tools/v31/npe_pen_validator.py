"""N/PE/PEN auxiliary-core gate. The reference table is user-confirmed, not a statutory table."""
from decimal import Decimal, InvalidOperation
import re

RULE_ID = "CABLE-AUX-SECTION-TABLE-001"
PEN_RULE_ID = "CABLE-PEN-IDENTITY-001"
REFERENCE = {
    Decimal("2.5"): Decimal("1.5"), Decimal("4"): Decimal("2.5"),
    Decimal("6"): Decimal("4"), Decimal("10"): Decimal("6"),
    Decimal("16"): Decimal("10"), Decimal("25"): Decimal("16"),
    Decimal("35"): Decimal("16"), Decimal("50"): Decimal("25"),
    Decimal("70"): Decimal("35"), Decimal("95"): Decimal("50"),
    Decimal("120"): Decimal("70"), Decimal("150"): Decimal("70"),
    Decimal("185"): Decimal("95"), Decimal("240"): Decimal("120"),
    Decimal("300"): Decimal("150"), Decimal("400"): Decimal("185"),
}
TAIL = re.compile(r"(?P<n1>\d+)\s*[×xX*]\s*(?P<s1>\d+(?:\.\d+)?)\s*\+\s*(?P<n2>\d+)\s*[×xX*]\s*(?P<s2>\d+(?:\.\d+)?)\s*$")

def _d(v):
    try:
        x=Decimal(str(v)); return x if x.is_finite() else None
    except (InvalidOperation, ValueError, TypeError): return None

def validate_npe_pen(rows):
    checks=[]; findings=[]
    for row in rows:
        model=str(row.get("model",""))
        m=TAIL.search(model)
        if not m: continue
        n1,n2=int(m["n1"]),int(m["n2"])
        shape={(3,1):"3+1",(3,2):"3+2",(4,1):"4+1"}.get((n1,n2))
        if not shape:
            findings.append({"code":"AUX_STRUCTURE_UNSUPPORTED","severity":"HOLD","model":model}); continue
        main,aux=_d(m["s1"]),_d(m["s2"])
        if main is None or aux is None:
            findings.append({"code":"AUX_SECTION_PARSE_INVALID","severity":"HOLD","model":model}); continue
        expected=REFERENCE.get(main)
        if expected is None:
            findings.append({"code":"AUX_SECTION_MAIN_SIZE_UNMAPPED","severity":"HOLD","model":model,"main_section":str(main)}); continue
        roles=row.get("auxiliary_conductor_roles") or row.get("conductor_roles")
        roles=[str(x).upper() for x in roles] if roles else None
        if shape=="3+2":
            if roles is None:
                findings.append({"code":"AUXILIARY_FUNCTION_UNCONFIRMED","severity":"HOLD","model":model})
            elif sorted(roles)!=["N","PE"]:
                findings.append({"code":"AUXILIARY_FUNCTION_INVALID","severity":"HOLD","model":model,"roles":roles})
        if roles and "PEN" in roles:
            findings.append({"code":"PEN_CRITERIA_NOT_CONFIGURED","severity":"HOLD","rule_id":PEN_RULE_ID,"model":model})
        severity="PASS"
        if aux < expected:
            severity="HOLD"; findings.append({"code":"AUX_SECTION_BELOW_COMMON_REFERENCE","severity":"HOLD","rule_id":RULE_ID,"model":model,"expected_each":str(expected),"actual_each":str(aux),"note":"企业确认的常见搭配参考，不等同国家标准强制判定。"})
        elif aux > expected:
            severity="WARN"; findings.append({"code":"AUX_SECTION_OVERSIZED","severity":"WARN","rule_id":RULE_ID,"model":model,"expected_each":str(expected),"actual_each":str(aux),"note":"提示设计复核，不自动改写。"})
        checks.append({"rule_id":RULE_ID,"model":model,"structure":shape,"main_section":str(main),"expected_auxiliary_section_each":str(expected),"actual_auxiliary_section_each":str(aux),"roles":roles,"status":severity})
    status="HOLD" if any(x["severity"]=="HOLD" for x in findings) else "WARN" if findings else "PASS"
    return {"status":status,"checks":checks,"findings":findings}
