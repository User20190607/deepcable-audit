#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V30.0 Code-First Hybrid Runtime: deterministic-core MVP.

Standard-library only. This script does not call an LLM or launch agents.
It parses common cable models, applies exact authorized project mappings,
performs Decimal quantity conversion, detects selected risks, aggregates,
sorts, exports TSV-5 and runs a release gate.

The embedded rules are starter rules, not a certified national-standards
knowledge base. Review/freeze them before production use.
"""
from __future__ import annotations
import argparse, hashlib, json, re, sys
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Optional
from v30core.validation.twisted_pair_model_rule import normalize_four_core_twisted_model
from v30core.validation.twisted_pair_quantity_rule import apply_four_core_twisted_quantity

VERSION = "30.0.0-alpha1"
PREFIXES = {
    # GB/T 19666-2019: 无卤(W) + 低烟(D) + 阻燃(ZA/ZB/ZC/ZD) + 耐火(N/NJ/NS)
    "WDZBN","WDZCN","WDZAN","WDZDN","WDZN",
    "WDZBNJ","WDZCNJ","WDZANJ","WDZBNS","WDZCNS","WDZANS",
    "WDZB","WDZC","WDZA","WDZD","WDZ","WDN","WD",
    "WDZB1","WDZB2","WDZB1N","WDZB2N",
    "WDUZA","WDUZB","WDUZC","WDUZD","WDUZN","WDUZAN","WDUZBN","WDUZCN","WDUZ","WDU",
    "ZAN","ZBN","ZCN","ZDN","ZRN","ZANJ","ZBNJ","ZCNJ","ZANS","ZBNS","ZCNS",
    "ZRA","ZRB","ZRC","ZCN","ZB","ZC","ZA","ZD","ZR","N","NJ","NS","NH"
}
PRODUCTS = {
    "RYJSP","RYJYP","RYJY","RYJS","RYJP","RYSP","RVVSP","RVVPS","RVVP","RVV","RVSP","RVS","N-RVS","RV",
    "RYYSP","RYYP","RYY","RYS","RYJ","RY",
    "YJLHV","YJLHY","YJLV","YJLY","YJVR","YJVP","YJ(F)Y","YJFE","YJ(F)YR","YJV","YJY","VLV","VV","YY","BLVV",
    "NG-A","YTTW","PV1-F","DJYPV","DJYYP","DJYVP","DJYPVP","DJYJPV","BYJR","BYJS","BYJ","BYR","BVR","BVV","BV",
    "KVVRP3","KVVRP2","KVVRP","KVVR","KVVP4","KVVP3","KVVP2","KVVP","KVV",
    "KYJVRP3","KYJVRP2","KYJVRP","KYJVR","KYJVP4","KYJVP3","KYJVP2","KYJVP","KYJV",
    "KYJYRP3","KYJYRP2","KYJYRP","KYJYR","KYJYP4","KYJYP3","KYJYP2","KYJYP","KYJY",
    "KYYRP","KYYR","KYYP3","KYYP2","KYYP","KYY",
    "JHS","BTTRZ","BBTRZ","BTTZ","YTTWY"
}
PRODUCTS_BY_LENGTH = sorted(PRODUCTS, key=len, reverse=True)
WIRE_PRODUCTS = {"BV","BVR","BYJ","BYR","BYJR","BYJS","RYJ"}
PVC_PRODUCTS = {
    "YJV","YJLV","VLV","YJLHV","YJVR","YJVP","VV","BV","BVR","BVV",
    "RV","RVV","RVS","RVVP","RVSP","RVVSP","RVVPS",
    "KVV","KVVP","KVVR","KVVRP","KVVP2","KVVP3","KVVP4","KVVRP2","KVVRP3",
    "KYJV","KYJVR","KYJVP","KYJVRP","KYJVP2","KYJVP3","KYJVP4","KYJVRP2","KYJVRP3",
}
PE_SHEATH_PRODUCTS = {
    "YJY","YJLY","YJLHY","YJ(F)Y","YJ(F)YR","YY","RYJY","RYY","RYYP",
    "KYJY","KYJYR","KYJYP","KYJYRP","KYJYP2","KYJYP3","KYJYP4","KYJYRP2","KYJYRP3",
    "KYY","KYYR","KYYP","KYYRP","KYYP2","KYYP3",
}
FLEXIBLE_OR_WIRE_NO_ARMOR = {
    "BV","BVR","BVV","RV","RVS","RVV","RVVP","RVSP","RVVSP","RVVPS",
    "BYJ","BYR","BYJR","BYJS","RY","RYJ","RYS","RYY","RYYP","RYSP","RYJS","RYJP","RYJY","RYJYP","RYJSP","RYYSP",
}
POWER_PRODUCTS = {"YJV","YJY","YJLV","YJLY","YJLHV","YJLHY","VLV","VV","YY","YJVR","YJVP","YJ(F)Y","YJ(F)YR","YJFE"}
CONTROL_PRODUCTS = {
    "KVV","KVVP","KVVR","KVVRP","KVVP2","KVVP3","KVVP4","KVVRP2","KVVRP3",
    "KYJV","KYJVR","KYJVP","KYJVRP","KYJVP2","KYJVP3","KYJVP4","KYJVRP2","KYJVRP3",
    "KYJY","KYJYR","KYJYP","KYJYRP","KYJYP2","KYJYP3","KYJYP4","KYJYRP2","KYJYRP3",
    "KYY","KYYR","KYYP","KYYRP","KYYP2","KYYP3",
}
ARMOR_CODE_RE = re.compile(r"^(?:22|23|32|33|42|43|62|63|72|73|92|93)")
CONTROL_DASH_ARMOR_RE = re.compile(r"-(22|23|32|33|42|43|62|63|72|73|92|93)(?=-|$)")
WIRE_300_500 = {"BVV","BLVV","RVV","RYJY","RYY","JHS"}
PAIR_300_300 = {"RVS","N-RVS","RYJS","RYS","RVVP","RVSP","RYSP","RYJSP","RYJYP","RVVSP","RYYSP","RYYP"}
AUX_SECTION_REFERENCE = {"4":"2.5","6":"4","10":"6","16":"10","25":"16","35":"16","50":"25","70":"35","95":"50","120":"70","150":"70","185":"95","240":"120","300":"150"}
COLOR_ORDER = ["黄","绿","红","蓝","双","黑","白","棕"]
COLOR_ALIASES = {"地线":"双","黄绿":"双","黄绿双色":"双","双色":"双"}
CORE_RE = re.compile(r"(?P<expr>(?:\d+\s*[×xX*]\s*)?\d+(?:\.\d+)?(?:\s*\+\s*\d+\s*[×xX*]\s*\d+(?:\.\d+)?)*?)\s*(?:mm(?:²|2)?|m㎡|㎡|平方)?\s*$", re.I)
VOLTAGE_RE = re.compile(r"(?<![\w.])(?P<v>(?:DC\s*\d+(?:/\d+)?\s*V|\d+(?:\.\d+)?/\d+(?:\.\d+)?\s*kV|\d+(?:\.\d+)?\s*kV|\d+/\d+\s*V|\d+\s*V))", re.I)
INSTALL_SUFFIX_RE = re.compile(
    r"\s+(?P<inst>(?:(?:SC|JDG|KBG|MT|PC|PVC|RC|FPC|TC|CP)\d{1,3}|CT|MR|PR|SR|WC|CC|FC|WE|CE|FE|SCE|BC|CLC|ACC)"
    r"(?:\s*/\s*(?:(?:SC|JDG|KBG|MT|PC|PVC|RC|FPC|TC|CP)\d{1,3}|CT|MR|PR|SR|WC|CC|FC|WE|CE|FE|SCE|BC|CLC|ACC))*)\s*$",
    re.I,
)
PREFIX_TYPO_MAP = {"WDAZN": "WDZAN"}
PREFIX_SUSPECT_MAP = {"DZCN": "WDZCN", "DZBN": "WDZBN", "DZAN": "WDZAN"}

@dataclass
class Component:
    cores: Optional[int]
    section: str

@dataclass
class ModelAST:
    original: str
    prefix: Optional[str]
    product: Optional[str]
    grade: Optional[str]
    voltage: Optional[str]
    components: list[Component]
    core_expression: Optional[str]
    category: str
    unknown_tokens: list[str]
    armor: Optional[str] = None

def decimal(value: Any, field: str = "quantity") -> Decimal:
    if value is None or isinstance(value, bool):
        raise ValueError(f"{field} must be a decimal-compatible value")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Invalid {field}: {value!r}")
    if not result.is_finite():
        raise ValueError(f"{field} must be finite")
    return result

def fmt(value: Decimal) -> str:
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s

def normalize_x(s: str) -> str:
    s = s.replace("＊", "×").replace("ｘ", "×")
    return re.sub(r"(?<=\d)\s*[xX*]\s*(?=\d)", "×", s)

def find_prefix(s: str) -> Optional[str]:
    u = re.sub(r"^\s*B[12]-", "", s, flags=re.I)
    m = re.match(r"^\s*([A-Za-z0-9]+)(?=-)", u)
    if not m:
        return None
    p = m.group(1).upper()
    return p if p in PREFIXES else None

def find_product(s: str) -> Optional[str]:
    u = s.upper()
    for p in PRODUCTS_BY_LENGTH:
        # Products ending with shield digit (e.g. KVVP2, KYJYRP2) must not steal the first digit of armor (e.g. KYJYRP23).
        tail = r"(?=[\s\-]|$)" if p[-1].isdigit() else r"(?=[\s\-0-9]|$)"
        if re.search(rf"(?<![A-Z]){re.escape(p)}{tail}", u):
            return p
    for p in PRODUCTS_BY_LENGTH:
        if u.startswith(p) and len(u) > len(p) and u[len(p)].isdigit():
            return p
    return None

def extract_armor(no_core: str, product: Optional[str]) -> Optional[str]:
    if not product:
        return None
    u = no_core.upper()
    m = re.search(rf"(?<![A-Z]){re.escape(product)}(?P<armor>-?(?:22|23|32|33|42|43|62|63|72|73|92|93))(?![0-9])", u)
    return m.group("armor") if m else None

SINGLE_CORE_PRODUCTS = WIRE_PRODUCTS | {"BVV"}

def parse_components(expr: Optional[str], product: Optional[str]) -> list[Component]:
    if not expr:
        return []
    out = []
    for part in normalize_x(expr).replace(" ", "").split("+"):
        if "×" in part:
            a, b = part.split("×", 1)
            if not a.isdigit():
                return []
            out.append(Component(int(a), b))
        else:
            out.append(Component(1 if product in SINGLE_CORE_PRODUCTS else None, part))
    return out

def default_voltage(product: Optional[str], comps: list[Component]) -> Optional[str]:
    # Exact locked profiles from references/voltage.md and the migrated V30 rulebook.
    if product in {"BVR", "BYJR"}:
        return "450/750V"
    if product == "RV":
        if not comps:
            return None
        try:
            return "300/500V" if Decimal(comps[0].section) < Decimal("1.5") else "450/750V"
        except InvalidOperation:
            return None
    if product in {"BV", "BYJ", "BYR", "BYJS", "RYJ"}:
        if not comps:
            return None
        try:
            section = Decimal(comps[0].section)
            if section <= Decimal("1"):
                return "300/500V"
            if section >= Decimal("1.5"):
                return "450/750V"
            return None
        except InvalidOperation:
            return None
    if product in POWER_PRODUCTS:
        if not comps:
            return None
        try:
            return "0.6/1kV" if Decimal(comps[0].section) >= Decimal("1.5") else None
        except InvalidOperation:
            return None
    if product in CONTROL_PRODUCTS:
        return "450/750V"
    if product in WIRE_300_500:
        return "300/500V"
    if product in PAIR_300_300:
        return "300/300V"
    if product in {"DJYPV", "DJYYP", "DJYVP", "DJYPVP", "DJYJPV"}:
        return "300/500V"
    if product == "PV1-F":
        return "DC1500V"
    if product in {"BTTZ", "BTTRZ", "BBTRZ", "YTTWY", "YTTW", "NG-A"}:
        return "0.6/1kV"
    return None

def preprocess_model_text(text: str) -> tuple[str, dict[str, Any]]:
    """Strip installation/pairing markers and fix deterministic typos before parsing."""
    working = str(text or "").strip()
    audit: dict[str, Any] = {}
    lead_m = re.match(r"^\s*([+＋]+)\s*(.+)$", working)
    if lead_m:
        audit["leading_plus"] = True
        working = lead_m.group(2).strip()
    suffixes: list[str] = []
    while True:
        m = INSTALL_SUFFIX_RE.search(working)
        if not m or m.start() == 0:
            break
        suffixes.insert(0, m.group("inst").upper())
        working = working[:m.start()].rstrip()
    if suffixes:
        audit["installation_suffixes"] = suffixes
    fixed_v = re.sub(r"(?i)(?<![\w.])0\.6\s*/\s*1\s*v(?![a-z])", "0.6/1kV", working)
    if fixed_v != working:
        audit["voltage_typo_fixed"] = "0.6/1V->0.6/1kV"
        working = fixed_v
    pref_m = re.match(r"^\s*([A-Za-z0-9]+)(?=-)", working)
    if pref_m:
        raw_pref = pref_m.group(1).upper()
        if raw_pref in PREFIX_TYPO_MAP:
            target_pref = PREFIX_TYPO_MAP[raw_pref]
            audit["prefix_typo_fixed"] = f"{raw_pref}->{target_pref}"
            working = target_pref + working[pref_m.end():]
    dedup_m = re.match(r"^\s*([A-Za-z0-9]+)-\1-", working, re.I)
    if dedup_m:
        audit["dedup_prefix"] = dedup_m.group(1).upper()
        working = working[:dedup_m.start(1)] + dedup_m.group(1) + "-" + working[dedup_m.end():]
    nnh_m = re.match(r"^\s*N-NH-", working, re.I)
    if nnh_m:
        audit["dedup_prefix"] = "N-NH->N"
        working = "N-" + working[nnh_m.end():]

    # User-authorized global power-cable mapping; YJY prefix completion follows below.
    # Exact token boundary excludes YJ(F)E and YJFER.
    yje_m = re.match(r"^\\s*(?:(?P<prefix>WDZ[A-Z0-9]*|WDU[A-Z0-9]*|N|ZA|ZAN|ZB|ZC|ZR|ZCN|ZBN|ZDN)-)?YJE(?=-|\\s|$)", working, re.I)
    if yje_m:
        prefix = yje_m.group("prefix")
        working = (prefix + "-" if prefix else "") + "YJY" + working[yje_m.end():]
        audit["product_mapping"] = "YJE->YJY"

    # User-confirmed product-code corrections; model-only transformations.
    yjfe_m = re.match(r"^\s*(?:(?:WDZ-)+)?YJ\(F\)E(?=-|\s|$)", working, re.I)
    if yjfe_m:
        working = "WDZ-YJ(F)Y" + working[yjfe_m.end():]
        audit["product_mapping"] = "YJ(F)E->WDZ-YJ(F)Y"
    else:
        yjfer_m = re.match(r"^\s*(?:(?:WDZ-)+)?YJFER(?=-|\s|$)", working, re.I)
        if yjfer_m:
            working = "YJ(F)YR" + working[yjfer_m.end():]
            audit["product_mapping"] = "YJFER->YJ(F)YR"
    if re.search(r"(?<![A-Z0-9])YJRV(?=-|\s|$)", working, re.I):
        working = re.sub(r"(?<![A-Z0-9])YJRV(?=-|\s|$)", "YJVR", working, count=1, flags=re.I)
        audit["product_mapping"] = "YJRV->YJVR"

    # User-authorized power-cable mappings only: WDZ/WDZA/WDZN/WDZAN/WDZB-YJV -> same-grade WDZ*-YJY.
    # Exact YJV token matching intentionally excludes KYJV/KYJVP/KYJVRP control-cable families.
    wdz_yjv_m = re.match(
        r"^\s*(?P<prefix>WDZ(?:AN|A|N|B)?)-YJV(?P<armor>22|23|32|33|62|63|72|73)?(?=-|\s|$)",
        working, re.I
    )
    if wdz_yjv_m:
        source_prefix = wdz_yjv_m.group("prefix").upper()
        armor = wdz_yjv_m.group("armor") or ""
        working = f"{source_prefix}-YJY{armor}" + working[wdz_yjv_m.end():]
        audit["product_mapping"] = f"{source_prefix}-YJV->{source_prefix}-YJY"

    # User-authorized control-cable mapping. Only explicit WDZ-prefixed PVC-coded
    # KYJV products trigger material-exclusion correction. Bare ZA/ZB/N prefixes
    # are not authorization; text-description triggers require explicit evidence.
    control_map = {"KYJVP2-22":"KYJYP2-23","KYJV22":"KYJY23","KYJV32":"KYJY33","KYJVP2":"KYJYP2","KYJVP3":"KYJYP3","KYJVP4":"KYJYP4","KYJVP":"KYJYP","KYJV":"KYJY"}
    control_m = re.match(r"^\\s*(?P<prefix>WDZ(?:[ABCD])?N?)-(?P<product>KYJVP2-22|KYJV22|KYJV32|KYJVP2|KYJVP3|KYJVP4|KYJVP|KYJV)(?=-|\\s|$)", working, re.I)
    if control_m:
        prefix = control_m.group("prefix").upper()
        product = control_m.group("product").upper()
        allowed_prefixes = {"KYJV": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}, "KYJVP": {"WDZA","WDZB","WDZC"}, "KYJVP2": {"WDZA","WDZB","WDZC"}, "KYJVP3": {"WDZA"}, "KYJVP4": {"WDZA"}, "KYJV22": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}, "KYJV32": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}, "KYJVP2-22": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}}
        if prefix in allowed_prefixes[product]:
            target = control_map[product]
            working = f"{prefix}-{target}" + working[control_m.end():]
            audit["control_cable_material_mapping"] = f"{prefix}-{product}->{prefix}-{target}"

    # YJY power-cable family: complete WDZ prefix and preserve the source fire grade.
    yjy_m = re.match(r"^\s*(?:(?P<prefix>[A-Za-z0-9]+)-)?YJY(?P<armor>22|23|32|33|62|63|72|73)?(?=-|\s|$)", working, re.I)
    if yjy_m:
        prefix = (yjy_m.group("prefix") or "").upper()
        armor = yjy_m.group("armor") or ""
        prefix_map = {"": "WDZ", "N": "WDZN", "ZA": "WDZA", "ZAN": "WDZAN", "ZB": "WDZB", "ZC": "WDZC"}
        target_prefix = prefix_map.get(prefix)
        if prefix.startswith(("WDZ", "WDU")):
            target_prefix = prefix
        if armor == "22":
            armor = "23"
            audit["armor_mapping"] = "YJY22->YJY23"
        if target_prefix:
            working = f"{target_prefix}-YJY{armor}" + working[yjy_m.end():]
            if prefix != target_prefix:
                audit["yjy_prefix_completed"] = f"{prefix or '(none)'}->{target_prefix}"
    return working, audit

def parse_model(text: str) -> ModelAST:
    original = str(text or "").strip()
    preprocessed, _ = preprocess_model_text(original)
    s = normalize_x(preprocessed)
    if "网线" in original or re.search(r"\b(?:CAT6|CAT5E)\b", original.upper()):
        return ModelAST(original, None, None, None, None, [], None, "weak-current", [])
    prefix, product = find_prefix(s), find_product(s)
    vm = VOLTAGE_RE.search(s)
    voltage = None
    no_voltage = s
    if vm:
        voltage = re.sub(r"\s+", "", vm.group("v"))
        voltage = voltage.replace("KV", "kV").replace("kv", "kV")
        voltage = {"0.3/0.5kV": "300/500V", "0.45/0.75kV": "450/750V", "0.3/0.3kV": "300/300V"}.get(voltage, voltage)
        no_voltage = s[:vm.start()] + " " + s[vm.end():]
    cm = CORE_RE.search(no_voltage)
    expr = normalize_x(cm.group("expr")).replace(" ", "") if cm else None
    no_core = no_voltage[:cm.start()] if cm else no_voltage
    armor = extract_armor(no_core, product)
    comps = parse_components(expr, product)
    grade_m = re.search(r"(?<![A-Z0-9])B([12])(?![A-Z0-9])", s.upper())
    grade = f"B{grade_m.group(1)}" if grade_m else None
    remainder = no_core.upper()
    prod_token = f"{product}{armor}" if (product and armor) else product
    for token in (prefix, prod_token, product, "B1", "B2", "FY1"):
        if token:
            remainder = re.sub(re.escape(token), " ", remainder)
    remainder = re.sub(r"[\s\-_:：,，()（）]", "", remainder)
    unknown = [remainder] if remainder else []
    if product in POWER_PRODUCTS:
        category = "power"
    elif product in CONTROL_PRODUCTS:
        category = "control"
    elif product in WIRE_PRODUCTS or product == "BVV":
        category = "building-wire"
    elif product in PAIR_300_300 or product in {"RY","RYJ","RYY","RYYP"}:
        category = "communication/soft"
    elif product:
        category = "special"
    else:
        category = "other"
    voltage = voltage or default_voltage(product, comps)
    return ModelAST(original, prefix, product, grade, voltage, comps, expr, category, unknown, armor=armor)

def canonical_model(ast: ModelAST) -> Optional[str]:
    if ast.category == "weak-current":
        return ast.original
    if not ast.product:
        return None
    prod_str = f"{ast.product}{ast.armor or ''}"
    head = [x for x in (ast.prefix, prod_str, ast.grade, ast.voltage) if x]
    if not ast.components:
        return "-".join(head)
    rendered = []
    for c in ast.components:
        rendered.append(f"{c.cores}×{c.section}" if c.cores is not None else c.section)
    return "-".join(head) + " " + "+".join(rendered)

def exact_mapping(raw: str, mappings: list[dict[str, Any]], scope: str) -> Optional[dict[str, Any]]:
    key = normalize_x(raw).strip().upper()
    for m in mappings:
        src = normalize_x(str(m.get("source_model", ""))).strip().upper()
        if src == key and m.get("scope", "current-batch") in {scope, "global"} and m.get("authorization_ref"):
            return m
    return None

def validate_ast(ast: ModelAST) -> list[dict[str, str]]:
    findings = []
    if ast.category == "weak-current":
        return findings
    if not ast.product:
        findings.append({"code":"UNKNOWN_PRODUCT","severity":"HOLD","field":"model","message":"无法识别产品型号，保留原文并等待确认。"})
        return findings
    if ast.unknown_tokens:
        suspect_hints = [f"{tok}->{PREFIX_SUSPECT_MAP[tok]}" for tok in ast.unknown_tokens if tok in PREFIX_SUSPECT_MAP]
        msg = f"型号中存在未解析字段：{ast.unknown_tokens}"
        if suspect_hints:
            msg += f"（疑似前缀缺字，建议核对：{', '.join(suspect_hints)}）"
        finding: dict[str, Any] = {"code":"UNKNOWN_TOKENS","severity":"HOLD","field":"model","message":msg}
        if suspect_hints:
            finding["suggested_prefix_fixes"] = suspect_hints
        findings.append(finding)
    is_halogen_free = bool((ast.prefix and ast.prefix.startswith(("WDZ", "WDU"))) or ast.grade == "B1")
    armor_digits = ast.armor.lstrip("-") if ast.armor else ""
    if ast.prefix and ast.prefix.startswith(("WDZ", "WDU")) and ast.product in PVC_PRODUCTS:
        findings.append({"code":"HALOGEN_FREE_PVC_CONFLICT","severity":"HOLD","field":"model","message":"低烟无卤前缀与当前识别的PVC材料产品代码存在冲突；需要完整、已授权的映射。"})
    elif is_halogen_free and armor_digits.endswith("2"):
        findings.append({"code":"HALOGEN_FREE_PVC_CONFLICT","severity":"HOLD","field":"model","message":f"低烟无卤或B1级前缀与含PVC外护套的铠装代号 {ast.armor} 存在冲突，外护套应为聚烯烃（末位3，如23/33/63）。"})
    if ast.product in PE_SHEATH_PRODUCTS and armor_digits.endswith("2"):
        findings.append({"code":"SHEATH_ARMOR_MATERIAL_MISMATCH","severity":"HOLD","field":"model","message":f"聚乙烯/聚烯烃护套产品 {ast.product} 在国标 GB/T 12706/9330 中不与PVC外护套铠装 {ast.armor} 组合，请核对是否应为 V+{armor_digits} 或 Y+{armor_digits[:-1]}3。"})
    if ast.category == "power" and len(ast.components) == 1 and ast.components[0].cores == 1 and armor_digits[:1] in {"2", "3", "4", "5"}:
        findings.append({"code":"SINGLE_CORE_MAGNETIC_ARMOR","severity":"HOLD","field":"model","message":f"单芯交流电力电缆严禁使用磁性钢带/钢丝铠装 {ast.armor}，应改用非磁性铠装（62/63/72/73）。"})
    if ast.product in FLEXIBLE_OR_WIRE_NO_ARMOR and ast.armor:
        findings.append({"code":"WIRE_OR_CORD_ARMOR_CONFLICT","severity":"HOLD","field":"model","message":f"电线/软线产品 {ast.product} 通常不带金属铠装代号 {ast.armor}，请核对是否误标。"})
    if ast.prefix and re.search(r"B[12]", ast.prefix):
        findings.append({"code":"NONSTANDARD_GRADE_PREFIX_COMPOUND","severity":"WARN","field":"model","message":f"前缀 {ast.prefix} 将GB 31247燃烧等级混拼其中，建议规范拆分为阻燃无卤前缀与独立后缀 -B1/-B2。"})
    if not ast.voltage:
        findings.append({"code":"VOLTAGE_UNRESOLVED","severity":"HOLD","field":"voltage","message":"未找到明确电压或适用的缺省电压规则。"})
    if len(ast.components) >= 2:
        main, aux = ast.components[0], ast.components[1]
        expected = AUX_SECTION_REFERENCE.get(main.section) if main.cores is not None and aux.cores is not None else None
        if expected and Decimal(aux.section) != Decimal(expected):
            findings.append({"code":"AUX_SECTION_REFERENCE_DEVIATION","severity":"WARN","field":"core_expression","message":f"主芯{main.section}mm²的采购参考辅芯为{expected}mm²，当前为{aux.section}mm²；仅提示，不自动改值。"})
    return findings

def status_of(findings: list[dict[str, str]]) -> str:
    order = {"PASS":0,"WARN":1,"HOLD":2,"BLOCK":3,"INCOMPLETE":4}
    return max((x["severity"] for x in findings), key=lambda x: order.get(x, 4)) if findings else "PASS"

def process_row(src: dict[str, Any], mappings: Optional[list[dict[str, Any]]] = None,
                scope: str = "current-batch", default_bale_length: str = "100") -> dict[str, Any]:
    mappings = mappings or []
    raw = str(src.get("model", src.get("model_text", ""))).strip()
    if not raw:
        raise ValueError("Each row requires model or model_text")
    rid = str(src.get("row_id") or "ROW-" + hashlib.sha1((raw+"|"+str(src.get("quantity"))).encode()).hexdigest()[:12].upper())
    mapping = exact_mapping(raw, mappings, scope)
    working = str(mapping["target_model"]) if mapping else raw
    _, prep_audit = preprocess_model_text(working)
    ast = parse_model(working)
    model_rule_audit = normalize_four_core_twisted_model(ast)
    findings = validate_ast(ast)
    quantity = decimal(src.get("quantity"))
    original_quantity, original_unit = quantity, str(src.get("unit", "m")).strip()
    # Canonicalize length-unit aliases for final procurement output while retaining original_unit for audit.
    unit, pack_length = ({"米": "m", "M": "m", "m": "m"}.get(original_unit, original_unit)), src.get("pack_length_m")
    if unit in {"扎", "捆"}:
        quantity *= decimal(pack_length if pack_length is not None else default_bale_length, "pack_length_m")
        unit = "m"
    elif unit in {"卷", "圈"} and ast.product in WIRE_PRODUCTS:
        # Building wire rolls use the configured standard pack length (100 m by default).
        # An explicit pack_length_m on the source row overrides the default.
        quantity *= decimal(pack_length if pack_length is not None else default_bale_length, "pack_length_m")
        unit = "m"
    quantity_before_twisted_pair_multiplier = quantity
    quantity, quantity_rule_audit = apply_four_core_twisted_quantity(quantity, model_rule_audit)
    if quantity_rule_audit["applied"]:
        conversion_note = f"4芯{model_rule_audit['family']}按两组两芯表示；型号2×{model_rule_audit['section']}，数量×2"
        src_remark = str(src.get("remark", "") or "")
        src["remark"] = "；".join(x for x in (src_remark, conversion_note) if x)
    color = str(src.get("color", "")).strip()
    color = COLOR_ALIASES.get(color, color)
    if color and color not in COLOR_ORDER:
        findings.append({"code":"UNKNOWN_COLOR","severity":"HOLD","field":"color","message":f"无法识别颜色：{color}"})
    model = canonical_model(ast) or working
    return {
        "row_id":rid,"source_id":str(src.get("source_id", "")),"raw_model":raw,
        "working_model":working,"model":model,"unit":unit,"quantity":fmt(quantity),
        "quantity_basis":src.get("quantity_basis", "source-defined"),"remark":str(src.get("remark", "") or ""),
        "color":color,"category":ast.category,"ast":asdict(ast),"findings":findings,
        "status":status_of(findings),"scope":src.get("scope", scope),
        "original_quantity":fmt(original_quantity),"original_unit":original_unit,
        "model_rule_audit":model_rule_audit,
        "quantity_before_twisted_pair_multiplier":fmt(quantity_before_twisted_pair_multiplier),
        "quantity_rule_audit":quantity_rule_audit,
        "quantity_evidence":src.get("quantity_evidence"),
        "quantity_evidence_required":bool(src.get("quantity_evidence_required", False)),
        "preprocessing_audit":prep_audit,
        "mapping_audit":({"source_model":raw,"target_model":working,"authorization_ref":mapping["authorization_ref"],"scope":mapping.get("scope",scope)} if mapping else None)
    }

def sort_key(row: dict[str, Any]):
    ranks = {"power":0,"special":1,"control":2,"building-wire":3,"communication/soft":4,"weak-current":5,"other":6}
    comps = row.get("ast", {}).get("components", [])
    section = Decimal(comps[0]["section"]) if comps else Decimal("0")
    core_count = sum(int(c.get("cores") or 1) for c in comps)
    return (ranks.get(row.get("category"), 9), -section, -core_count)

def aggregate_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple, dict[str, Any]] = {}
    for idx, row in enumerate(rows):
        key = (row["model"], row["unit"], row["quantity_basis"], row["status"], row["scope"])
        if key not in groups:
            groups[key] = {"model":row["model"],"unit":row["unit"],"quantity_decimal":Decimal("0"),
                           "quantity_basis":row["quantity_basis"],"status":row["status"],"scope":row["scope"],
                           "category":row["category"],"ast":row["ast"],"first_index":idx,
                           "colors":{},"remarks":[],"source_rows":[],"findings":[]}
        g = groups[key]
        q = Decimal(row["quantity"])
        g["quantity_decimal"] += q
        if row["color"]:
            g["colors"][row["color"]] = g["colors"].get(row["color"], Decimal("0")) + q
        if row["remark"] and row["remark"] not in g["remarks"]:
            g["remarks"].append(row["remark"])
        g["source_rows"].append({"row_id":row["row_id"],"source_id":row["source_id"],"raw_model":row["raw_model"],
                                 "original_quantity":row["original_quantity"],"original_unit":row["original_unit"],
                                 "normalized_model":row["model"],
                                 "quantity_before_twisted_pair_multiplier":row["quantity_before_twisted_pair_multiplier"],
                                 "quantity_after_conversion":row["quantity"],
                                 "model_rule_audit":row["model_rule_audit"],
                                 "quantity_rule_audit":row["quantity_rule_audit"],
                                 "quantity_evidence":row.get("quantity_evidence"),
                                 "quantity_evidence_required":row.get("quantity_evidence_required", False),
                                 "color":row["color"]})
        for f in row["findings"]:
            if f not in g["findings"]: g["findings"].append(f)
    out = []
    for g in groups.values():
        color_text = "".join(f"{c}{fmt(g['colors'][c])}" for c in COLOR_ORDER if c in g["colors"])
        remark = "｜".join(([color_text] if color_text else []) + g["remarks"])
        g["quantity"] = fmt(g.pop("quantity_decimal"))
        g["remark"] = remark
        g.pop("colors"); g.pop("remarks")
        out.append(g)
    return sorted(out, key=lambda x: (sort_key(x), x["first_index"]))

def render_tsv5(rows: list[dict[str, Any]]) -> str:
    lines = []
    for r in rows:
        fields = [str(r["model"]), str(r["unit"]), str(r["quantity"]), "", str(r.get("remark", ""))]
        fields = [x.replace("\t", " ").replace("\r", " ").replace("\n", " ") for x in fields]
        lines.append("\t".join(fields))
    return "\n".join(lines)

def apply_patch(rows: list[dict[str, Any]], patch: dict[str, Any]) -> list[dict[str, Any]]:
    allowed = {"model", "quantity", "unit", "remark"}
    field, rid = patch.get("target_path"), patch.get("row_id")
    if field not in allowed: raise ValueError(f"Patch field not allowed: {field}")
    if not patch.get("authorization_ref"): raise ValueError("Patch requires authorization_ref")
    result = [dict(r) for r in rows]
    found = [r for r in result if r.get("row_id") == rid]
    if len(found) != 1: raise ValueError(f"Expected exactly one row for {rid}, found {len(found)}")
    target = found[0]
    if str(target.get(field)) != str(patch.get("before_value")):
        raise ValueError(f"Snapshot conflict for {rid}.{field}")
    after = patch.get("after_value")
    if field == "quantity": after = fmt(decimal(after, "patch quantity"))
    before = target.get(field)
    target[field] = after
    target.setdefault("patch_log", []).append({"target_path":field,"before_value":before,"after_value":after,
                                                "authorization_ref":patch["authorization_ref"],"patch_id":patch.get("patch_id")})
    return result

def release_gate(source_rows: list[dict[str, Any]], groups: list[dict[str, Any]], tsv: str) -> dict[str, Any]:
    errors = []
    ids = [r["row_id"] for r in source_rows]
    if not source_rows:
        errors.append("No source rows")
    if len(ids) != len(set(ids)):
        errors.append("Duplicate row_id")
    for r in source_rows:
        if r["status"] in {"HOLD", "BLOCK", "INCOMPLETE", "ERROR"}:
            errors.append(f"{r['row_id']} status={r['status']}")

    # Compare quantity conservation independently for each unit; never add
    # metres to rolls/pieces as if they were the same unit.
    source_by_unit: dict[str, Decimal] = {}
    group_by_unit: dict[str, Decimal] = {}
    for r in source_rows:
        source_by_unit[r["unit"]] = source_by_unit.get(r["unit"], Decimal("0")) + Decimal(r["quantity"])
    for r in groups:
        group_by_unit[r["unit"]] = group_by_unit.get(r["unit"], Decimal("0")) + Decimal(r["quantity"])
    if source_by_unit != group_by_unit:
        errors.append(f"Quantity conservation failed by unit: source={source_by_unit}, grouped={group_by_unit}")

    # If a group contains color detail, the colors must account for the full
    # group quantity. This prevents silently incomplete color allocation.
    for g in groups:
        colored_rows = [x for x in g["source_rows"] if x.get("color")]
        if colored_rows:
            color_total = sum((Decimal(x["quantity_after_conversion"]) for x in colored_rows), Decimal("0"))
            if color_total != Decimal(g["quantity"]):
                errors.append(f"Color allocation incomplete for {g['model']}: colors={color_total}, total={g['quantity']}")

    for n, line in enumerate(tsv.splitlines(), 1):
        if len(line.split("\t")) != 5:
            errors.append(f"TSV line {n} is not five columns")
    status = "HELD" if errors else ("RELEASED_WITH_WARNINGS" if any(r["status"] == "WARN" for r in source_rows) else "RELEASED")
    return {
        "status": status,
        "errors": errors,
        "source_row_count": len(source_rows),
        "aggregated_row_count": len(groups),
        "source_quantity_by_unit": {k: fmt(v) for k, v in source_by_unit.items()},
        "aggregated_quantity_by_unit": {k: fmt(v) for k, v in group_by_unit.items()},
        "engine_version": VERSION,
    }

def run_pipeline(payload: dict[str, Any]) -> dict[str, Any]:
    scope = payload.get("scope", "current-batch")
    rows = [process_row(r, payload.get("project_mappings", []), scope, str(payload.get("default_bale_length_m", "100"))) for r in payload.get("rows", [])]
    groups = aggregate_rows(rows)
    tsv = render_tsv5(groups)
    gate = release_gate(rows, groups, tsv)
    return {"engine_version":VERSION,"batch_id":payload.get("batch_id"),"scope":scope,
            "source_rows":rows,"aggregated_rows":groups,"tsv5":tsv,"release_gate":gate}

def main() -> int:
    ap = argparse.ArgumentParser(description="V30.0 deterministic cable-list core")
    ap.add_argument("--input", required=True, help="Input JSON")
    ap.add_argument("--output", help="TSV-5 output path (default: stdout)")
    ap.add_argument("--audit", help="Full audit JSON output path")
    args = ap.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    result = run_pipeline(payload)
    if args.output:
        Path(args.output).write_text(result["tsv5"] + ("\n" if result["tsv5"] else ""), encoding="utf-8")
    else:
        print(result["tsv5"])
    if args.audit:
        Path(args.audit).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    gate = result["release_gate"]
    print(f"[V30] {gate['status']} | source={gate['source_row_count']} | grouped={gate['aggregated_row_count']} | totals={gate['source_quantity_by_unit']}", file=sys.stderr)
    for e in gate["errors"]: print(f"[GATE] {e}", file=sys.stderr)
    return 0 if gate["status"] in {"RELEASED","RELEASED_WITH_WARNINGS"} else 2

if __name__ == "__main__":
    raise SystemExit(main())