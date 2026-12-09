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
