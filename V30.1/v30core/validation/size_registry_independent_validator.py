"""Independent audit for nominal conductor sizes and common auxiliary pairings.

Intentionally does not import either primary validator or either JSON registry.
The local reference snapshots make drift detectable through regression tests.
"""
from __future__ import annotations
import re
from decimal import Decimal

# Provisional configured nominal-size set; see registry metadata for limitations.
_INDEPENDENT_NOMINAL = {Decimal(x) for x in (
 "0.5","0.75","1","1.5","2.5","4","6","10","16","25","35","50","70",
 "95","120","150","185","240","300","400","500","630","800","1000",
 "1200","1400","1600","1800","2000","2500"
)}
# User-supplied common reference only; not a normative national-standard table.
_INDEPENDENT_AUX = {
 Decimal("2.5"):Decimal("1.5"), Decimal("4"):Decimal("2.5"),
 Decimal("6"):Decimal("4"), Decimal("10"):Decimal("6"),
 Decimal("16"):Decimal("10"), Decimal("25"):Decimal("16"),
 Decimal("35"):Decimal("16"), Decimal("50"):Decimal("25"),
 Decimal("70"):Decimal("35"), Decimal("95"):Decimal("50"),
 Decimal("120"):Decimal("70"), Decimal("150"):Decimal("70"),
 Decimal("185"):Decimal("95"), Decimal("240"):Decimal("120"),
 Decimal("300"):Decimal("150"), Decimal("400"):Decimal("185"),
}
_COMPONENT=re.compile(r"(?P<n>\d+)\s*[×xX*]\s*(?P<s>\d+(?:\.\d+)?)")
_TAIL=re.compile(r"(?P<n1>\d+)\s*[×xX*]\s*(?P<s1>\d+(?:\.\d+)?)\s*\+\s*(?P<n2>\d+)\s*[×xX*]\s*(?P<s2>\d+(?:\.\d+)?)\s*$")


def audit_nominal_sizes_independently(rows):
    findings=[]
    for row in rows:
        model=str(row.get("model",""))
        ids=list(row.get("source_row_ids",[]))
        for m in _COMPONENT.finditer(model):
            size=Decimal(m.group("s"))
            if size not in _INDEPENDENT_NOMINAL:
                findings.append({"rule_id":"CABLE-NOMINAL-SIZE-001","code":"INDEPENDENT_NOMINAL_SIZE_NOT_IN_REFERENCE_SET","severity":"HOLD","model":model,"source_row_ids":ids,"section_mm2":str(size)})
    return findings


def audit_auxiliary_pairings_independently(rows):
    findings=[]
    for row in rows:
        model=str(row.get("model",""))
        m=_TAIL.search(model)
        if not m: continue
        shape=(int(m.group("n1")),int(m.group("n2")))
        if shape not in {(3,1),(3,2),(4,1)}: continue
        main,actual=Decimal(m.group("s1")),Decimal(m.group("s2"))
        expected=_INDEPENDENT_AUX.get(main)
        if expected is None:
            findings.append({"rule_id":"CABLE-AUX-SIZING-REFERENCE-001","code":"INDEPENDENT_AUX_REFERENCE_MAIN_SIZE_UNMAPPED","severity":"HOLD","model":model,"source_row_ids":list(row.get("source_row_ids",[])),"main_section_mm2":str(main)})
        elif actual!=expected:
            findings.append({"rule_id":"CABLE-AUX-SIZING-REFERENCE-001","code":"INDEPENDENT_AUXILIARY_SIZE_BELOW_COMMON_REFERENCE_HOLD" if actual < expected else "INDEPENDENT_AUXILIARY_SIZE_ABOVE_COMMON_REFERENCE_WARN","severity":"HOLD" if actual < expected else "WARN","model":model,"source_row_ids":list(row.get("source_row_ids",[])),"reference_auxiliary_section_each_mm2":str(expected),"actual_auxiliary_section_each_mm2":str(actual),"normative_status":"NOT_A_NATIONAL_STANDARD_REQUIREMENT"})
    return findings
