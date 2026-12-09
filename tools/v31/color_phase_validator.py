"""Validate explicit conductor colour/phase assignments without inventing colours."""
PHASE_ORDER=("黄","绿","红")
VDE_ORDER=("棕","黑","灰")
NEUTRAL="蓝"
PE="黄绿双色"

def validate_color_phase(row):
    colors=row.get("conductor_colors")
    if not colors: return []
    colors=[str(x).strip() for x in colors]
    findings=[]
    allowed=set(PHASE_ORDER)|{NEUTRAL,PE}|set(VDE_ORDER)
    unknown=[x for x in colors if x not in allowed]
    if unknown:
      findings.append({"code":"COLOR_TOKEN_UNKNOWN","severity":"HOLD","row_id":row.get("row_id"),"colors":unknown})
      return findings
    if "蓝" in colors and colors.count("蓝")!=1:
      findings.append({"code":"NEUTRAL_COLOR_DUPLICATE","severity":"HOLD","row_id":row.get("row_id")})
    if "黄绿双色" in colors and colors.count("黄绿双色")!=1:
      findings.append({"code":"PE_COLOR_DUPLICATE","severity":"HOLD","row_id":row.get("row_id")})
    phase=[x for x in colors if x in PHASE_ORDER or x in VDE_ORDER]
    if phase and phase not in [list(PHASE_ORDER),list(VDE_ORDER)] and len(phase)>1:
      findings.append({"code":"PHASE_COLOR_ORDER_INVALID","severity":"HOLD","row_id":row.get("row_id"),"actual":phase,"allowed":[list(PHASE_ORDER),list(VDE_ORDER)]})
    if "蓝" in colors and "黄绿双色" not in colors and len(colors)>=3:
      findings.append({"code":"NEUTRAL_PE_ROLE_INCOMPLETE","severity":"HOLD","row_id":row.get("row_id"),"message":"有N线颜色但未提供PE颜色；不得自动补色。"})
    return findings

def validate_color_segments(row):
    segments=row.get("color_segments")
    if not segments: return []
    from decimal import Decimal, InvalidOperation
    findings=[]
    try:
      total=sum((Decimal(str(v)) for v in segments.values()),Decimal("0"))
      declared=Decimal(str(row["quantity"]))
    except (InvalidOperation,KeyError,ValueError):
      return [{"code":"COLOR_SEGMENT_QUANTITY_INVALID","severity":"HOLD","row_id":row.get("row_id")}]
    if total!=declared:
      findings.append({"code":"COLOR_SEGMENT_TOTAL_MISMATCH","severity":"HOLD","row_id":row.get("row_id"),"segments_total":str(total),"declared_quantity":str(declared)})
    return findings


def allocate_phase_roles(row):
    """Return explicit conductor-to-role assignments from a supplied colour sequence."""
    colors=row.get("conductor_colors")
    if not colors: return []
    colors=[str(x).strip() for x in colors]
    if len(colors)==5 and colors[:3] in [list(PHASE_ORDER),list(VDE_ORDER)] and colors[3:]==[NEUTRAL,PE]:
        phase_names=("L1","L2","L3")
        return [{"conductor_index":i+1,"color":color,"role":phase_names[i]} for i,color in enumerate(colors[:3])] + [
          {"conductor_index":4,"color":NEUTRAL,"role":"N"},
          {"conductor_index":5,"color":PE,"role":"PE"}]
    if len(colors)==3 and colors[1:]==[NEUTRAL,PE] and colors[0] in set(PHASE_ORDER)|set(VDE_ORDER):
        return [{"conductor_index":1,"color":colors[0],"role":"L1"},
                {"conductor_index":2,"color":NEUTRAL,"role":"N"},
                {"conductor_index":3,"color":PE,"role":"PE"}]
    if len(colors)==3 and colors==list(PHASE_ORDER):
        return [{"conductor_index":i+1,"color":color,"role":f"L{i+1}"} for i,color in enumerate(colors)]
    if len(colors)==3 and colors==list(VDE_ORDER):
        return [{"conductor_index":i+1,"color":color,"role":f"L{i+1}"} for i,color in enumerate(colors)]
    return []
