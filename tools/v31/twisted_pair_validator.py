"""Separate model and quantity rules for twisted-pair cables."""
from decimal import Decimal
import re

MODEL_RULE="CABLE-TWISTED-4CORE-MODEL-001"
QTY_RULE="CABLE-TWISTED-4CORE-QUANTITY-002"
FAMILIES={"RVS","RYS","RYJS"}

def apply_twisted_pair(row):
    model=str(row["model"]); qty=Decimal(str(row["quantity"]))
    family_match=re.search(r"(?<![A-Z0-9])(RVS|RYS|RYJS)(?=[\s-])",model,re.I)
    if not family_match: return [row], []
    family=family_match.group(1).upper()
    spec_match=re.search(r"(?P<count>\d+)\s*[×xX*]\s*(?P<section>\d+(?:\.\d+)?)\s*$",model)
    if not spec_match: return [row], [{"code":"TWISTED_PAIR_STRUCTURE_UNRESOLVED","severity":"HOLD","row_id":row.get("row_id")}]
    cores=int(spec_match["count"]); section=spec_match["section"]
    factor={4:2,7:4}.get(cores,1) if family=="RYJS" else (2 if cores==4 else 1)
    if cores not in ({2,4,7} if family=="RYJS" else {2,4}):
        return [row],[{"code":"TWISTED_PAIR_CORE_COUNT_UNSUPPORTED","severity":"HOLD","model":model}]
    # Keep the manufacturer's physical core expression. Model normalization and
    # pair-equivalent quantity are separate fields; never synthesize 2×2×S.
    out=dict(row)
    before=qty; after=before*Decimal(factor)
    out["quantity"]=after
    out.setdefault("rule_trace",[]).extend([
      {"rule_id":MODEL_RULE,"applied":cores==4,"source_core_count":cores,"section":section,"model_preserved":True},
      {"rule_id":QTY_RULE,"applied":factor!=1,"factor":str(factor),"before":str(before),"after":str(after)}
    ])
    if cores==4:
      out["twisted_pair_structure"]="2×"+section
    elif cores==7:
      out["twisted_pair_structure"]="4×"+section
    else:
      out["twisted_pair_structure"]=str(cores)+"×"+section
    return [out],[]

def validate_ryjsp(model):
    m=re.search(r"(?<![A-Z0-9])RYJSP(?=[\s-])",str(model),re.I)
    if not m: return []
    spec=re.search(r"(?P<pairs>\d+)\s*[×xX*]\s*2\s*[×xX*]\s*(?P<section>\d+(?:\.\d+)?)\s*$",str(model))
    if not spec:
      return [{"code":"RYJSP_PAIR_NOTATION_INVALID","severity":"HOLD","model":model}]
    if int(spec["pairs"])<1:
      return [{"code":"RYJSP_PAIR_COUNT_INVALID","severity":"HOLD","model":model}]
    return []
