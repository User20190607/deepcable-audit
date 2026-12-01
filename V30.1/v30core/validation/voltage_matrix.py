"""Prompt-derived voltage validation for V30.1.

Rule precedence:
1) exact authorized project override;
2) explicit source voltage (preserve; report conflicts rather than silently replace);
3) high-priority references/voltage.md lock table;
4) V29.1 M4 and the migrated V30 rulebook defaults;
5) unresolved cases HOLD.

This module validates serialized output and source lineage. It does not claim
manufacturer-specific certification.
"""
from __future__ import annotations
import re
from decimal import Decimal, InvalidOperation
from typing import Any

# Longest tokens first. Product identity is kept distinct from voltage family.
PRODUCT_RULES: dict[str, dict[str, Any]] = {
    # Explicit high-priority references/voltage.md lock table
    "RVV": {"kind":"FIXED","voltage":"300/500V","rule_id":"VOLT-RVV-300-500"},
    "RYJY": {"kind":"FIXED","voltage":"300/500V","rule_id":"VOLT-RYJY-300-500"},
    "RYY": {"kind":"FIXED","voltage":"300/500V","rule_id":"VOLT-RYY-300-500"},
    "JHS": {"kind":"FIXED","voltage":"300/500V","rule_id":"VOLT-JHS-300-500"},
    "RVVP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RVVP-300-300"},
    "RVSP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RVSP-300-300"},
    "RYYP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RYYP-300-300"},
    "RYJYP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RYJYP-300-300"},
    "RYJSP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RYJSP-300-300"},
    "RVS": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RVS-300-300"},
    "N-RVS": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-N-RVS-300-300"},
    "RYJS": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RYJS-300-300"},
    "RYS": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RYS-300-300"},
    "RYSP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RYSP-300-300"},
    "RVVSP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RVVSP-300-300"},
    "RYYSP": {"kind":"FIXED","voltage":"300/300V","rule_id":"VOLT-RYYSP-300-300"},
    "BVV": {"kind":"FIXED","voltage":"300/500V","rule_id":"VOLT-BVV-300-500"},
    "BLVV": {"kind":"FIXED","voltage":"300/500V","rule_id":"VOLT-BLVV-300-500"},
    "BVR": {"kind":"FIXED","voltage":"450/750V","rule_id":"VOLT-BVR-450-750"},
    "BYJR": {"kind":"FIXED","voltage":"450/750V","rule_id":"VOLT-BYJR-450-750"},
    "BV": {"kind":"SECTION","rule_id":"VOLT-BV-SECTION"},
    "BYJ": {"kind":"SECTION","rule_id":"VOLT-BYJ-SECTION"},
    "BYR": {"kind":"SECTION","rule_id":"VOLT-BYR-SECTION"},
    "BYJS": {"kind":"SECTION","rule_id":"VOLT-BYJS-SECTION"},
    "RV": {"kind":"RV_SECTION","rule_id":"VOLT-RV-SECTION"},
    "RYJ": {"kind":"SECTION","rule_id":"VOLT-RYJ-SECTION"},
    "CONTROL": {"kind":"FIXED","voltage":"450/750V","rule_id":"VOLT-CONTROL-450-750"},
    "COMPUTER": {"kind":"FIXED","voltage":"300/500V","rule_id":"VOLT-COMPUTER-300-500"},
    "PV1-F": {"kind":"FIXED","voltage":"DC1500V","rule_id":"VOLT-PV1F-DC1500"},
    "POWER": {"kind":"POWER","voltage":"0.6/1kV","rule_id":"VOLT-POWER-LV"},
    "MINERAL": {"kind":"FIXED","voltage":"0.6/1kV","rule_id":"VOLT-MINERAL-LV"},
    "NO_POWER_VOLTAGE": {"kind":"NONE","rule_id":"VOLT-NOT-APPLICABLE"},
}

CONTROL_PRODUCTS = (
    "KVVRP3","KVVRP2","KVVRP","KVVR","KVVP4","KVVP3","KVVP2","KVVP","KVV",
    "KYJVRP3","KYJVRP2","KYJVRP","KYJVR","KYJVP4","KYJVP3","KYJVP2","KYJVP","KYJV",
    "KYJYRP3","KYJYRP2","KYJYRP","KYJYR","KYJYP4","KYJYP3","KYJYP2","KYJYP","KYJY",
    "KYYRP","KYYR","KYYP3","KYYP2","KYYP","KYY",
)
COMPUTER_PRODUCTS = ("DJYPV","DJYYP","DJYVP","DJYPVP","DJYJPV")
POWER_PRODUCTS = ("YJLHV","YJLHY","YJLV","YJLY","YJRV","YJVP","YJ(F)E","YJFE","YJFER","YJV","YJY","VLV","VV","YY")
MINERAL_PRODUCTS = ("BTTZ","BTTRZ","BBTRZ","YTTWY","YTTW","NG-A")
NO_VOLTAGE_PRODUCTS = ("CAT6","CAT5E")
PRODUCT_TOKENS = sorted(
    [x for x in PRODUCT_RULES if x not in {"CONTROL","COMPUTER","POWER","MINERAL","NO_POWER_VOLTAGE"}]
    + list(CONTROL_PRODUCTS) + list(COMPUTER_PRODUCTS) + list(POWER_PRODUCTS)
    + list(MINERAL_PRODUCTS) + list(NO_VOLTAGE_PRODUCTS),
    key=len, reverse=True
)
VOLTAGE_RE = re.compile(
    r"(?<![A-Z0-9])(?:DC\s*\d+(?:/\d+)?\s*V|"
    r"\d+(?:\.\d+)?/\d+(?:\.\d+)?\s*k?V|"
    r"\d+(?:\.\d+)?\s*kV|\d+/\d+\s*V)", re.I
)
SECTION_RE = re.compile(r"(?:^|[×xX*+\s])(\d+(?:\.\d+)?)(?=$|[+\s])")

def _norm_voltage(value: str) -> str:
    value = re.sub(r"\s+", "", str(value)).upper()
    if value.startswith("DC"):
        return "DC" + value[2:].replace("V", "") + "V"
    if value.endswith("KV"):
        return value[:-2] + "kV"
    return value

def _strip_prefixes(text: str) -> str:
    value = str(text or "").strip().upper().replace("＊", "*")
    # Strip known prefixes only at the beginning; do not collapse WDZN/WDZBN,
    # WDZC/WDZB, WDU or project-specific prefix identities in stored output.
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
    return value

def _find_product(text: str) -> str | None:
    value = _strip_prefixes(text)
    # Ignore voltage and core suffix while identifying the leading product code.
    value = re.sub(r"^(?:B1|B2)-", "", value)
    for token in PRODUCT_TOKENS:
        if re.match(rf"^{re.escape(token)}(?=$|[-\s×xX*0-9])", value):
            if token in CONTROL_PRODUCTS:
                return "CONTROL"
            if token in COMPUTER_PRODUCTS:
                return "COMPUTER"
            if token in POWER_PRODUCTS:
                return "POWER"
            if token in MINERAL_PRODUCTS:
                return "MINERAL"
            if token in NO_VOLTAGE_PRODUCTS:
                return "NO_POWER_VOLTAGE"
            return token
    return None

def identify_voltage_family(model: str) -> str | None:
    return _find_product(model)

def _section(model: str) -> Decimal | None:
    value = VOLTAGE_RE.sub(" ", str(model or ""))
    # Remove the product/prefix tokens and read the first conductor section.
    matches = re.findall(r"(?:^|[×xX*+\s-])(\d+(?:\.\d+)?)(?=$|[+\s])", value)
    # For conventional n×S or n×S+m×S cable notation, first section is the main
    # conductor. For 1×2×S pair notation, last section is the conductor section.
    core = re.search(r"(\d+(?:\.\d+)?(?:[×xX*]\d+(?:\.\d+)?)+(?:\+\d+(?:[×xX*]\d+(?:\.\d+)?)*)?)\s*$", value)
    if core:
        parts = re.findall(r"\d+(?:\.\d+)?", core.group(1))
        if len(parts) >= 3 and re.match(r"^\d+×2×", core.group(1)):
            return Decimal(parts[-1])
        if len(parts) >= 2:
            return Decimal(parts[1])
    # Single-section bare form, e.g. BYJ-2.5
    tail = re.search(r"[-\s](\d+(?:\.\d+)?)\s*(?:mm²|平方)?$", value, re.I)
    if tail:
        return Decimal(tail.group(1))
    return None

def _expected(rule: dict[str, Any], model: str) -> tuple[str | None, str | None]:
    kind = rule["kind"]
    if kind == "NONE":
        return None, None
    if kind == "FIXED":
        return rule["voltage"], None
    section = _section(model)
    if section is None:
        return None, "VOLTAGE_SECTION_UNRESOLVED"
    if kind == "POWER":
        if section < Decimal("1.5"):
            return None, "VOLTAGE_POWER_SMALL_SECTION_HOLD"
        return rule["voltage"], None
    if kind == "RV_SECTION":
        return ("300/500V" if section < Decimal("1.5") else "450/750V"), None
    if kind == "SECTION":
        if section <= Decimal("1.0"):
            return "300/500V", None
        if section >= Decimal("1.5"):
            return "450/750V", None
        return None, "VOLTAGE_THRESHOLD_GAP"
    return None, "VOLTAGE_RULE_UNRESOLVED"

def _source_map(source_rows: list[dict] | None) -> dict[str, dict]:
    out = {}
    for row in source_rows or []:
        rid = str(row.get("row_id", ""))
        if rid:
            out[rid] = row
    return out

def validate_voltage_matrix(
    rows: list[dict],
    *,
    source_rows: list[dict] | None = None,
    project_overrides: list[dict] | None = None,
) -> dict:
    findings, checks = [], []
    source_by_id = _source_map(source_rows)
    overrides = project_overrides or []
    for row in rows:
        model = str(row.get("model", ""))
        family = identify_voltage_family(model)
        if family is None:
            continue
        rule = PRODUCT_RULES[family]
        actual_match = VOLTAGE_RE.search(model)
        actual = _norm_voltage(actual_match.group(0)) if actual_match else None
        source_ids = [str(x) for x in row.get("source_row_ids", [])]
        source_models = [str(source_by_id[rid].get("raw_model", "")) for rid in source_ids if rid in source_by_id]
        source_explicit = []
        for raw in source_models:
            m = VOLTAGE_RE.search(raw)
            if m:
                source_explicit.append(_norm_voltage(m.group(0)))
        override = next((x for x in overrides
                         if x.get("authorization_ref")
                         and x.get("scope") in {"global", row.get("scope", "current-batch")}
                         and any(str(x.get("source_model", "")).strip() == raw for raw in source_models)
                         and str(x.get("target_model", "")).strip() == model), None)
        if override:
            expected, hold_code = _norm_voltage(override["voltage"]), None
        elif source_explicit:
            expected = source_explicit[0] if len(set(source_explicit)) == 1 else None
            hold_code = "VOLTAGE_SOURCE_CONFLICT" if expected is None else None
            if expected is not None and rule["kind"] == "POWER":
                # Preserve explicit medium-voltage ratings; do not apply the LV default.
                medium = re.match(r"^(\d+(?:\.\d+)?)/", expected)
                if medium and Decimal(medium.group(1)) >= Decimal("6"):
                    hold_code = None
                else:
                    family_expected, family_hold = _expected(rule, model)
                    if family_hold:
                        hold_code = family_hold
                    elif family_expected and expected.upper() != family_expected.upper():
                        hold_code = "VOLTAGE_SOURCE_RULE_CONFLICT"
            elif expected is not None:
                family_expected, family_hold = _expected(rule, model)
                if family_hold:
                    hold_code = family_hold
                elif family_expected and expected.upper() != family_expected.upper():
                    hold_code = "VOLTAGE_SOURCE_RULE_CONFLICT"
        else:
            expected, hold_code = _expected(rule, model)
        finding = None
        if hold_code:
            finding = {"code":hold_code,"severity":"HOLD","model":model,"family":family,
                       "source_voltages":source_explicit,
                       "message":"电压缺少可执行依据或来源存在冲突；保留原值并待确认。"}
        elif rule["kind"] == "NONE":
            finding = None
        elif not actual:
            finding = {"code":"VOLTAGE_MISSING","severity":"BLOCK","model":model,
                       "family":family,"expected":expected,"rule_id":rule["rule_id"]}
        elif expected and actual.upper() != expected.upper():
            code = "VOLTAGE_SOURCE_RULE_CONFLICT" if source_explicit else "VOLTAGE_MISMATCH"
            finding = {"code":code,"severity":"HOLD" if source_explicit else "BLOCK",
                       "model":model,"family":family,"actual":actual,"expected":expected,
                       "source_voltages":source_explicit,"rule_id":rule["rule_id"]}
        checks.append({"model":model,"family":family,"actual":actual,"expected":expected,
                       "status":"PASS" if finding is None else finding["severity"],
                       "rule_id":rule["rule_id"],"source_models":source_models})
        if finding:
            findings.append(finding)
    return {"status":"PASS" if not findings else ("HOLD" if any(x["severity"]=="HOLD" for x in findings) else "BLOCK"),
            "checks":checks,"findings":findings,"matrix_version":"V30.1-VOLTAGE-2.0",
            "checked_count":len(checks)}
