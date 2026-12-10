"""Independent, separately implemented release audits for V31 cable rules."""
from decimal import Decimal, InvalidOperation
import re

def _num(x):
    try:
        n=Decimal(str(x)); return n if n.is_finite() else None
    except (InvalidOperation,ValueError,TypeError): return None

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

def audit_composite_cable_to_single_core(source_rows, normalized_rows):
    """Reconcile each emitted single-core section and length against source 3+1+1."""
    out=[]; byid={}
    for row in normalized_rows:
        for rid in row.get("source_row_ids",[row.get("row_id")]):
            byid.setdefault(str(rid),[]).append(row)
    for src in source_rows:
        raw=str(src.get("raw_model",src.get("model",""))).strip()
        if not re.search(r"(?<![A-Z0-9])YJV(?![A-Z0-9])",raw,re.I): continue
        match=re.search(r"(\d+\s*[×xX*]\s*\d+(?:\.\d+)?(?:\s*\+\s*(?:\d+\s*[×xX*]\s*)?\d+(?:\.\d+)?){2})(?:mm²|mm2|平方)?$",raw,re.I)
        if not match: continue
        parsed=[]
        for term in match.group(1).split("+"):
            m=re.fullmatch(r"\s*(?:(\d+)\s*[×xX*]\s*)?(\d+(?:\.\d+)?)\s*",term)
            if m is None: parsed=[]; break
            parsed.append((int(m.group(1)) if m.group(1) else 1,_num(m.group(2))))
        if len(parsed)!=3 or [x[0] for x in parsed]!=[3,1,1] or any(x[1] is None for x in parsed): continue
        qty=_num(src.get("quantity")); unit=str(src.get("unit","")).strip()
        if qty is None:
            out.append({"code":"INDEPENDENT_COMPOSITE_SOURCE_QUANTITY_INVALID","severity":"BLOCK","row_id":src.get("row_id")}); continue
        if unit in {"卷","圈"}: route=qty*Decimal(100)
        elif unit in {"m","米","M"}: route=qty
        else:
            out.append({"code":"INDEPENDENT_COMPOSITE_SOURCE_UNIT_INVALID","severity":"BLOCK","row_id":src.get("row_id"),"unit":unit}); continue
        expected={}
        for count,section in parsed:
            key=format(section.normalize(),"f")
            expected[key]=expected.get(key,Decimal(0))+route*Decimal(count)
        actual={}; malformed=[]
        for item in byid.get(str(src.get("row_id")),[]):
            m=re.search(r"(?:^|\s)1[×xX*](\d+(?:\.\d+)?)$",str(item.get("model","")))
            n=_num(item.get("quantity"))
            if m is None or n is None: malformed.append(str(item.get("model"))); continue
            key=format(Decimal(m.group(1)).normalize(),"f")
            actual[key]=actual.get(key,Decimal(0))+n
        if malformed or actual!=expected:
            out.append({"code":"INDEPENDENT_COMPOSITE_TO_SINGLE_CORE_RECONCILIATION_FAILED","severity":"BLOCK","row_id":src.get("row_id"),"expected":{k:format(v,"f") for k,v in expected.items()},"actual":{k:format(v,"f") for k,v in actual.items()},"malformed":malformed})
    return out
