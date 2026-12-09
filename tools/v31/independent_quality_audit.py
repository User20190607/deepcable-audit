"""Independent, separately implemented release audits for V31 cable rules."""
from decimal import Decimal, InvalidOperation
import re

def _num(x):
    try:
        n=Decimal(str(x)); return n if n.is_finite() else None
    except (InvalidOperation,ValueError,TypeError): return None

def audit_npe_pen(rows):
    table={"2.5":"1.5","4":"2.5","6":"4","10":"6","16":"10","25":"16","35":"16","50":"25","70":"35","95":"50","120":"70","150":"70","185":"95","240":"120","300":"150","400":"185"}
    pattern=re.compile(r"(\d+)\s*[×xX*]\s*(\d+(?:\.\d+)?)\s*\+\s*(\d+)\s*[×xX*]\s*(\d+(?:\.\d+)?)\s*$")
    out=[]
    for row in rows:
        m=pattern.search(str(row.get("model","")))
        if not m: continue
        a,b=int(m.group(1)),int(m.group(3))
        kind={(3,1):"3+1",(3,2):"3+2",(4,1):"4+1"}.get((a,b))
        if not kind:
            out.append({"code":"INDEPENDENT_AUX_SHAPE_UNSUPPORTED","severity":"HOLD","model":row.get("model")}); continue
        main,actual=_num(m.group(2)),_num(m.group(4))
        if main is None or actual is None or str(main) not in table:
            out.append({"code":"INDEPENDENT_AUX_REFERENCE_UNAVAILABLE","severity":"HOLD","model":row.get("model")}); continue
        target=Decimal(table[str(main)])
        roles=row.get("auxiliary_conductor_roles") or row.get("conductor_roles")
        roles=[str(x).upper() for x in roles] if roles else None
        if actual<target: out.append({"code":"INDEPENDENT_AUX_SECTION_BELOW_REFERENCE","severity":"HOLD","model":row.get("model")})
        if actual>target: out.append({"code":"INDEPENDENT_AUX_SECTION_ABOVE_REFERENCE","severity":"WARN","model":row.get("model")})
        if kind=="3+2" and (roles is None or sorted(roles)!=["N","PE"]):
            out.append({"code":"INDEPENDENT_AUX_ROLE_UNCONFIRMED_OR_INVALID","severity":"HOLD","model":row.get("model")})
        if roles and "PEN" in roles:
            out.append({"code":"INDEPENDENT_PEN_CRITERIA_UNAVAILABLE","severity":"HOLD","model":row.get("model")})
    return out

def audit_twisted_pair(source_rows, normalized_rows):
    byid={}
    for row in normalized_rows:
        for rid in row.get("source_row_ids",[row.get("row_id")]):
            byid.setdefault(str(rid),[]).append(row)
    out=[]
    for src in source_rows:
        raw=str(src.get("raw_model",src.get("model","")))
        m=re.search(r"(?<![A-Z0-9])RYJS(?=[\s-]).*?(\d+)\s*[×xX*]\s*(\d+(?:\.\d+)?)\s*$",raw,re.I)
        if not m: continue
        cores=int(m.group(1)); factor={4:2,7:4}.get(cores,1)
        if cores not in (2,4,7): 
            out.append({"code":"INDEPENDENT_RYJS_CORE_COUNT_INVALID","severity":"HOLD","row_id":src.get("row_id")}); continue
        linked=byid.get(str(src.get("row_id")),[])
        if len(linked)!=1:
            out.append({"code":"INDEPENDENT_TWISTED_LINEAGE_INVALID","severity":"BLOCK","row_id":src.get("row_id")}); continue
        before=_num(src.get("quantity")); after=_num(linked[0].get("quantity"))
        if before is None or after is None or after!=before*Decimal(factor):
            out.append({"code":"INDEPENDENT_TWISTED_QUANTITY_INVALID","severity":"BLOCK","row_id":src.get("row_id"),"factor":factor})
    return out

def audit_byj_expansion(source_rows, normalized_rows):
    out=[]; byid={}
    for row in normalized_rows:
        for rid in row.get("source_row_ids",[row.get("row_id")]):
            byid.setdefault(str(rid),[]).append(row)
    for src in source_rows:
        raw=str(src.get("raw_model",src.get("model","")))
        if not re.search(r"(?<![A-Z0-9])BYJ(?:R)?(?=[\s-])",raw,re.I): continue
        if not re.search(r"\b3\s*[×xX*]\s*\d+(?:\.\d+)?\s*$",raw): continue
        linked=byid.get(str(src.get("row_id")),[])
        qty=_num(src.get("quantity"))
        if len(linked)!=3 or qty is None or sum((_num(x.get("quantity")) or Decimal(0) for x in linked),Decimal(0))!=qty*3:
            out.append({"code":"INDEPENDENT_BYJ_THREE_CORE_EXPANSION_INVALID","severity":"BLOCK","row_id":src.get("row_id")})
        if any(not re.search(r"\b1\s*[×xX*]\s*\d+(?:\.\d+)?\s*$",str(x.get("model",""))) for x in linked):
            out.append({"code":"INDEPENDENT_BYJ_OUTPUT_NOT_SINGLE_CORE","severity":"BLOCK","row_id":src.get("row_id")})
    return out
