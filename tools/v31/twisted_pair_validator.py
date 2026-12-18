"""Separate model and quantity rules for twisted-pair cables."""
from decimal import Decimal
import re

MODEL_RULE="RYJS-EVEN-CORE-MINIMUM-001"
QTY_RULE="RYJS-PAIR-QUANTITY-MULTIPLIER-001"
FAMILIES={"RVS","RYS","RYJS"}

def apply_twisted_pair(row):
    """Apply user-authorized RYJS even-core minimum and pair multiplier."""
    model=str(row["model"]); qty=Decimal(str(row["quantity"]))
    family_match=re.search(r"(?<![A-Z0-9])(RVS|RYS|RYJS)(?=[\\s-])",model,re.I)
    if not family_match: return [row], []
    family=family_match.group(1).upper()
    spec_match=re.search(r"(?P<count>\\d+)\\s*[×xX*]\\s*(?P<section>\\d+(?:\\.\\d+)?)\\s*$",model)
    if not spec_match: return [row], [{"code":"TWISTED_PAIR_STRUCTURE_UNRESOLVED","severity":"HOLD","row_id":row.get("row_id")}]
    requested=int(spec_match["count"]); section=spec_match["section"]
    if family!="RYJS":
        if requested not in {2,4}:
            return [row],[{"code":"TWISTED_PAIR_CORE_COUNT_UNSUPPORTED","severity":"HOLD","model":model}]
        actual=requested
        factor=actual//2
    else:
        actual=requested if requested % 2 == 0 else requested+1
        factor=actual//2
    out=dict(row)
    before=qty
    out["model"]=model[:spec_match.start("count")]+str(actual)+model[spec_match.end("count"):]
    out["quantity"]=before*Decimal(factor)
    out.setdefault("rule_trace",[]).extend([
      {"rule_id":MODEL_RULE,"applied":actual!=requested,"requested_core_count":requested,
       "actual_core_count":actual,"section":section,"reason":"MINIMUM_EVEN_CORE_COUNT_FOR_COMPLETE_TWISTED_PAIRS"},
      {"rule_id":QTY_RULE,"applied":factor!=1,"pair_count":factor,"factor":str(factor),
       "before":str(before),"after":str(out["quantity"])}
    ])
    out["twisted_pair_structure"]=str(actual//2)+" pairs × "+section
    out["requested_core_count"]=requested
    out["actual_core_count"]=actual
    return [out], []

def validate_ryjsp(model):
    m=re.search(r"(?<![A-Z0-9])RYJSP(?=[\s-])",str(model),re.I)
    if not m: return []
    spec=re.search(r"(?P<pairs>\d+)\s*[×xX*]\s*2\s*[×xX*]\s*(?P<section>\d+(?:\.\d+)?)\s*$",str(model))
    if not spec:
      return [{"code":"RYJSP_PAIR_NOTATION_INVALID","severity":"HOLD","model":model}]
    if int(spec["pairs"])<1:
      return [{"code":"RYJSP_PAIR_COUNT_INVALID","severity":"HOLD","model":model}]
    return []
