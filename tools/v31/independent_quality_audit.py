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
        m=re.search(r"(?<![A-Z0-9])RYJS(?=[\\s-]).*?(\\d+)\\s*[×xX*]\\s*(\\d+(?:\\.\\d+)?)\\s*$",raw,re.I)
        if not m: continue
        requested=int(m.group(1))
        actual=requested if requested%2==0 else requested+1
        factor=actual//2
        linked=byid.get(str(src.get("row_id")),[])
        if len(linked)!=1:
            out.append({"code":"INDEPENDENT_TWISTED_LINEAGE_INVALID","severity":"BLOCK","row_id":src.get("row_id")}); continue
        emitted=str(linked[0].get("model",""))
        em=re.search(r"(?<![A-Z0-9])RYJS(?=[\\s-]).*?(\\d+)\\s*[×xX*]\\s*(\\d+(?:\\.\\d+)?)\\s*$",emitted,re.I)
        before=_num(src.get("quantity")); after=_num(linked[0].get("quantity"))
        if em is None or int(em.group(1))!=actual:
            out.append({"code":"INDEPENDENT_RYJS_EVEN_CORE_MODEL_INVALID","severity":"BLOCK","row_id":src.get("row_id"),"expected_core_count":actual})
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


def audit_control_identities(rows, master):
    """Check serialized product identity independently against the source spelling."""
    lookup = {}
    for record in master["records"] + master["compatibility_records"]:
        if record["runtime"]["spec_check"] == "CONTROL":
            for spelling in [record["base_code"], *record.get("input_aliases", [])]:
                lookup[spelling] = record["base_code"]
    alternatives = "|".join(re.escape(code) for code in sorted(lookup, key=len, reverse=True))
    source_token = re.compile(r"(?:^|-)(" + alternatives + r")(?=$|[\s-]|\d+[×xX*＊])")
    findings = []
    for row in rows:
        if row["family"] != "CONTROL":
            continue
        match = source_token.search(re.sub(r"\s*-\s*", "-", row["raw_model"]))
        expected = lookup[match.group(1)] if match else None
        product = row["model"].split(" ", 1)[0].removesuffix("-" + row["voltage"])
        product = re.sub(r"-B[12]$", "", product)
        if expected is None or not (product == expected or product.endswith("-" + expected)):
            findings.append({"row_id": row["row_id"], "severity": "BLOCK",
                             "code": "INDEPENDENT_CONTROL_IDENTITY_MISMATCH"})
    return findings


def audit_source_fields(source, result, prefix_rules, control_products):
    """Compare the input fields with the serialized row before structural expansion."""
    raw = str(source.get("raw_model", source.get("model", ""))).strip()
    unit = str(source.get("unit", "")).strip()
    quantity = Decimal(str(source["quantity"]))
    errors = []
    if unit in {"卷", "圈"}:
        unit = "m"
        quantity *= 100
    if result["unit"] != ("m" if unit in {"米", "M"} else unit):
        errors.append("unit")
    if result["quantity"] != quantity:
        errors.append("quantity")
    note = str(source.get("remark", "")).strip()
    if raw.endswith("黄绿双色接地软铜线"):
        raw = raw.removesuffix("黄绿双色接地软铜线").rstrip("，, ")
        if "黄绿双色接地软铜线" not in note:
            note = (note + " 黄绿双色接地软铜线").strip()
    if result["remark"] != note:
        errors.append("remark")
    raw = re.sub(r"(?:mm²|mm2|平方)$", "", raw, flags=re.I).strip()
    head, _, spec = result["model"].partition(" ")
    voltage = result["voltage"]
    if voltage and not head.endswith("-" + voltage):
        errors.append("voltage")
    source_v = re.search(r"(?:^|[- ])(\d+(?:\.\d+)?/\d+(?:\.\d+)?)(kV|V)?(?=[- ]|$)", raw, re.I)
    if source_v:
        expected = source_v[1] + (source_v[2] or "kV")
        if expected.upper() != str(voltage).upper():
            errors.append("source_voltage")
        raw = raw[:source_v.start()] + " " + raw[source_v.end():]
    elif standalone := re.search(r"(?:^|[- ])(750V|DC[0-9]+V)(?=[- ]|$)", raw, re.I):
        if standalone[1].upper() != str(voltage).upper():
            errors.append("source_voltage")
        raw = raw[:standalone.start()] + " " + raw[standalone.end():]
    elif re.search(r"(?:^|-)BV-750-", raw):
        if voltage != "450/750V":
            errors.append("source_voltage")
        raw = raw.replace("BV-750-", "BV-")
    if raw.endswith("AWG"):
        if not spec.endswith("AWG") or voltage is not None:
            errors.append("wire_gauge")
        raw, spec = raw[:-3], spec.removesuffix("AWG")
    source_spec = re.search(r"(\d+(?:\.\d+)?(?:\s*[×xX*＊+]\s*\d+(?:\.\d+)?)*)$", raw)
    if source_spec:
        expected = re.sub(r"\s+", "", source_spec[1]).translate(str.maketrans("xX*＊", "××××"))
        product = raw[:source_spec.start()].strip(" -")
        if product.endswith("RVSP") and re.fullmatch(r"2×\d+(?:\.\d+)?", expected):
            expected = "1×" + expected
        elif "×" not in expected:
            expected = "1×" + expected
        if expected != spec.replace("*", "×"):
            errors.append("structure_or_section")
        # Ignore category aliases only when an active source mapping authorizes them.
        for rule in sorted(prefix_rules, key=lambda r: len(r.get("source_model_prefix", r.get("source_prefix", ""))), reverse=True):
            old = rule.get("source_model_prefix") or rule.get("source_prefix")
            new = rule.get("canonical_model_prefix") or rule.get("canonical_prefix")
            if old and new and (product == old or product.startswith(old + "-")):
                product = new + product[len(old):]
                break
        for alias, canonical in control_products.items():
            if alias != canonical:
                product = re.sub(r"(?<![A-Z0-9])" + re.escape(alias) + r"(?=-|$)", canonical, product)
        expected_head = head.removesuffix("-" + voltage) if voltage else head
        if product != expected_head:
            errors.append("product_or_grade")
    else:
        errors.append("source_spec_unresolved")
    return [{"row_id": result["row_id"], "severity": "BLOCK",
             "code": "SOURCE_FIELD_MISMATCH", "field": field} for field in errors]
