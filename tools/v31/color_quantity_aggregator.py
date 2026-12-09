"""Aggregate cable rows by canonical model/spec and collect colour quantities."""
from collections import defaultdict
from decimal import Decimal

COLOUR_ORDER=("黄","绿","红","蓝","双","白")
ALIASES={
    "黄":"黄","黄色":"黄",
    "绿":"绿","绿色":"绿",
    "红":"红","红色":"红",
    "蓝":"蓝","蓝色":"蓝",
    "双":"双","双色":"双","黄绿":"双","黄绿双色":"双",
    "白":"白","白色":"白",
}

def aggregate_colour_quantities(rows):
    grouped={}
    passthrough=[]
    for row in rows:
        remark=str(row.get("remark","")).strip()
        colour=ALIASES.get(remark)
        if colour is None:
            passthrough.append(dict(row))
            continue
        key=(row["model"],row["unit"],row.get("family",""))
        if key not in grouped:
            grouped[key]={**row,"quantity":Decimal("0"),"colour_quantities":defaultdict(Decimal)}
        grouped[key]["quantity"]+=Decimal(str(row["quantity"]))
        grouped[key]["colour_quantities"][colour]+=Decimal(str(row["quantity"]))
        grouped[key]["source_row_ids"].extend(row.get("source_row_ids",[]))
    output=[]
    for item in grouped.values():
        colour_parts=[]
        for colour in COLOUR_ORDER:
            amount=item["colour_quantities"].get(colour,Decimal("0"))
            if amount:
                colour_parts.append(f"{colour}{format(amount,'f')}")
        item["remark"]="".join(colour_parts)
        item.pop("colour_quantities",None)
        output.append(item)
    output.extend(passthrough)
    return sorted(output,key=lambda x:(x.get("family",""),x["model"],x["unit"],x.get("remark","")))
