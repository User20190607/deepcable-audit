"""BYJ three-single-core circuit expansion; circuit length is multiplied by three."""
from decimal import Decimal
import re

RULE_ID="CABLE-BYJ-THREE-SINGLE-CORE-CIRCUIT-001"

def expand_byj_circuit(row):
    model=str(row["model"])
    if not re.search(r"(?<![A-Z0-9])BYJ(?:R)?(?=[\s-])",model,re.I):
        return [row],[]
    tail=re.search(r"(?P<count>3)\s*[×xX*]\s*(?P<section>\d+(?:\.\d+)?)\s*$",model)
    if not tail: return [row],[]
    section=tail["section"]
    qty=Decimal(str(row["quantity"]))
    colors=row.get("conductor_colors")
    if colors and len(colors)!=3:
        return [],[{"code":"BYJ_COLOR_COUNT_MISMATCH","severity":"HOLD","row_id":row.get("row_id"),"expected":3,"actual":len(colors)}]
    prefix=model[:tail.start()].rstrip()
    output=[]
    for i in range(3):
        item=dict(row)
        item["model"]=prefix+" 1×"+section
        item["quantity"]=qty
        item["rule_trace"]=list(row.get("rule_trace",[]))+[{"rule_id":RULE_ID,"applied":True,"source_expression":"3×"+section,"output_expression":"1×"+section,"circuit_length":str(qty),"conductor_index":i+1}]
        if colors:
            item["conductor_colors"]=[colors[i]]
            item["remark"]=(str(row.get("remark","")).strip()+" "+str(colors[i])).strip()
        output.append(item)
    return output,[]
