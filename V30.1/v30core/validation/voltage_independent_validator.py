"""Independent voltage completeness audit.

This deliberately uses a compact, separately declared rule table and parser;
it does not call voltage_matrix.validate_voltage_matrix. It is a second
implementation for catching matrix/parser regressions, not a standards engine.
"""
from __future__ import annotations
import re
from decimal import Decimal

VOLTAGE_RE = re.compile(
    r"(?<![A-Z0-9])(?:DC\s*\d+(?:/\d+)?\s*V|"
    r"\d+(?:\.\d+)?/\d+(?:\.\d+)?\s*k?V|"
    r"\d+/\d+\s*V)", re.I
)
FIXED_300_500 = {"RVV","RYJY","RYY","JHS","BVV","BLVV"}
FIXED_300_300 = {"RVVP","RVSP","RYYP","RYJYP","RYJSP","RVS","N-RVS","RYJS","RYS","RYSP","RVVSP","RYYSP"}
FIXED_450_750 = {"BVR","BYJR"}
SECTION_300_500_450_750 = {"BV","BYJ","BYR","BYJS","RYJ"}
POWER = {"YJLHV","YJLHY","YJLV","YJLY","YJRV","YJVP","YJ(F)E","YJFE","YJFER","YJV","YJY","VLV","VV","YY"}
CONTROL = {
    "KVV","KVVR","KVVP","KVVRP","KVVP2","KVVP3","KVVP4","KVVRP2","KVVRP3",
    "KYJV","KYJVR","KYJVP","KYJVRP","KYJVP2","KYJVP3","KYJVP4","KYJVRP2","KYJVRP3",
    "KYJY","KYJYR","KYJYP","KYJYRP","KYJYP2","KYJYP3","KYJYP4","KYJYRP2","KYJYRP3",
    "KYY","KYYR","KYYP","KYYRP","KYYP2","KYYP3",
}
COMPUTER = {"DJYPV","DJYYP","DJYVP","DJYPVP","DJYJPV"}
MINERAL = {"BTTZ","BTTRZ","BBTRZ","YTTWY","YTTW","NG-A"}

def _norm(value):
    value = re.sub(r"\s+", "", value).upper()
    if value.startswith("DC"):
        return "DC" + value[2:].replace("V","") + "V"
    return value[:-2] + "kV" if value.endswith("KV") else value

def _product(model):
    value = str(model or "").strip().upper()
    prefixes = (
        "WDZBNJ","WDZCNJ","WDZANJ","WDZBNS","WDZCNS","WDZANS",
        "WDZBN","WDZCN","WDZAN","WDZDN","WDZN","WDZB2N","WDZB1N","WDZB2","WDZB1",
        "WDZB","WDZC","WDZA","WDZD","WDZ","WDN",
        "WDUZA","WDUZB","WDUZC","WDUZD","WDUZN","WDUZAN","WDUZBN","WDUZCN","WDUZ","WDU",
        "ZANJ","ZBNJ","ZCNJ","ZANS","ZBNS","ZCNS","ZAN","ZBN","ZCN","ZDN","ZRN",
        "ZRA","ZRB","ZRC","ZC","ZB","ZA","ZD","ZR","WD","NJ","NS","NH","N","B1","B2",
    )
    changed = True
    while changed:
        changed = False
        for prefix in prefixes:
            if value.startswith(prefix + "-"):
                value = value[len(prefix)+1:]
                changed = True
                break
    tokens = (FIXED_300_500 | FIXED_300_300 | FIXED_450_750 |
              SECTION_300_500_450_750 | POWER | CONTROL | COMPUTER | MINERAL | {"PV1-F"})
    for token in sorted(tokens, key=len, reverse=True):
        if re.match(rf"^{re.escape(token)}(?=$|[-\s×xX*0-9])", value):
            if token in CONTROL: return "CONTROL"
            if token in COMPUTER: return "COMPUTER"
            if token in POWER: return "POWER"
            if token in MINERAL: return "MINERAL"
            return token
    return None

def _section(model):
    value = VOLTAGE_RE.sub(" ", str(model or ""))
    m = re.search(r"(\d+(?:\.\d+)?(?:[×xX*]\d+(?:\.\d+)?)+(?:\+\d+(?:[×xX*]\d+(?:\.\d+)?)*)?)\s*$", value)
    if m:
        nums = re.findall(r"\d+(?:\.\d+)?", m.group(1))
        if len(nums) >= 3 and re.match(r"^\d+[×xX*]2[×xX*]", m.group(1)):
            return Decimal(nums[-1])
        return Decimal(nums[1])
    return None

def validate_voltage_completeness_independently(
    output_rows: list[dict], source_rows: list[dict] | None = None,
    project_overrides: list[dict] | None = None,
) -> list[dict]:
    source_map = {str(x.get("row_id")): x for x in (source_rows or [])}
    overrides = project_overrides or []
    findings = []
    for row in output_rows:
        model = str(row.get("model", ""))
        family = _product(model)
        if family is None:
            continue
        actual_match = VOLTAGE_RE.search(model)
        actual = _norm(actual_match.group(0)) if actual_match else None
        raw_models = [str(source_map[rid].get("raw_model",""))
                      for rid in map(str,row.get("source_row_ids",[])) if rid in source_map]
        source_volts = [_norm(m.group(0)) for raw in raw_models
                        if (m := VOLTAGE_RE.search(raw))]
        override = next((x for x in overrides if x.get("authorization_ref")
                         and x.get("scope") in {"global", row.get("scope", "current-batch")}
                         and x.get("target_model") == model
                         and x.get("source_model") in raw_models), None)
        expected = None
        code = None
        if override:
            expected = _norm(str(override.get("voltage","")))
        elif source_volts:
            if len(set(source_volts)) > 1:
                code = "INDEPENDENT_VOLTAGE_SOURCE_CONFLICT"
            else:
                expected = source_volts[0]
        elif family in FIXED_300_500:
            expected = "300/500V"
        elif family in FIXED_300_300:
            expected = "300/300V"
        elif family in FIXED_450_750 or family in CONTROL:
            expected = "450/750V"
        elif family in COMPUTER:
            expected = "300/500V"
        elif family in MINERAL:
            expected = "0.6/1kV"
        elif family == "PV1-F":
            expected = "DC1500V"
        elif family in SECTION_300_500_450_750 or family == "RV":
            section = _section(model)
            if section is None:
                code = "INDEPENDENT_VOLTAGE_SECTION_UNRESOLVED"
            elif family == "RV":
                expected = "300/500V" if section < Decimal("1.5") else "450/750V"
            elif section <= Decimal("1.0"):
                expected = "300/500V"
            elif section >= Decimal("1.5"):
                expected = "450/750V"
            else:
                code = "INDEPENDENT_VOLTAGE_THRESHOLD_GAP"
        elif family in POWER:
            section = _section(model)
            if section is None or section < Decimal("1.5"):
                code = "INDEPENDENT_VOLTAGE_POWER_SECTION_HOLD"
            else:
                expected = "0.6/1kV"
        if code:
            findings.append({"code":code,"severity":"HOLD","model":model,"family":family})
        elif expected and not actual:
            findings.append({"code":"INDEPENDENT_VOLTAGE_MISSING","severity":"BLOCK",
                             "model":model,"family":family,"expected":expected})
        elif expected and actual and expected.upper() != actual.upper():
            findings.append({"code":"INDEPENDENT_VOLTAGE_MISMATCH","severity":"BLOCK",
                             "model":model,"family":family,"actual":actual,"expected":expected})
    return findings
