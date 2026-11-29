"""Mandatory voltage completeness matrix derived from the existing V29.1/V30.1 prompt rules.

The prompt's defaults are conditional: explicit source voltage and project/row
exceptions take precedence. This module validates only recognized families and
does not promote project mappings into global rules.
"""
from __future__ import annotations
import re
from typing import Any

# Prompt-derived global defaults. Threshold families are evaluated against
# the parsed conductor section, not treated as one unconditional voltage.
VOLTAGE_MATRIX: dict[str, dict[str, Any]] = {
    "BYJ": {"status":"ACTIVE","kind":"SECTION_THRESHOLD","thresholds":[
        {"max_section":"1.0","voltage":"300/500V"},
        {"min_section":"1.5","voltage":"450/750V"}],
        "source":"V29.1 M4; V26.6.4 §7; threshold rule"},
    "BVR": {"status":"ACTIVE","kind":"SECTION_THRESHOLD","thresholds":[
        {"max_section":"1.0","voltage":"300/500V"},
        {"min_section":"1.5","voltage":"450/750V"}],
        "source":"V29.1 M4 BV/BVR/RV/BYJ/BYR/BYJR/RYJ threshold rule"},
    "RV": {"status":"ACTIVE","kind":"SECTION_THRESHOLD","thresholds":[
        {"max_section":"1.0","voltage":"300/500V"},
        {"min_section":"1.5","voltage":"450/750V"}],
        "source":"V29.1 M4"},
    "BYR": {"status":"ACTIVE","kind":"SECTION_THRESHOLD","thresholds":[
        {"max_section":"1.0","voltage":"300/500V"},
        {"min_section":"1.5","voltage":"450/750V"}],
        "source":"V29.1 M4"},
    "BYJR": {"status":"ACTIVE","kind":"SECTION_THRESHOLD","thresholds":[
        {"max_section":"1.0","voltage":"300/500V"},
        {"min_section":"1.5","voltage":"450/750V"}],
        "source":"V29.1 M4"},
    "RYJ": {"status":"ACTIVE","kind":"SECTION_THRESHOLD","thresholds":[
        {"max_section":"1.0","voltage":"300/500V"},
        {"min_section":"1.5","voltage":"450/750V"}],
        "source":"V29.1 M4"},
    "BVV": {"status":"ACTIVE","allowed":["300/500V"],"source":"V29.1 M4"},
    "BLVV": {"status":"ACTIVE","allowed":["300/500V"],"source":"V29.1 M4"},
    "RVV": {"status":"ACTIVE","allowed":["300/500V"],"source":"V29.1 M4"},
    "RYJY": {"status":"ACTIVE","allowed":["300/500V"],"source":"V29.1 M4"},
    "RYY": {"status":"ACTIVE","allowed":["300/500V"],"source":"V29.1 M4"},
    "JHS": {"status":"ACTIVE","allowed":["300/500V"],"source":"V29.1 M4"},
    "RVS": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RYJS": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RYS": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RVVP": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RVSP": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RYSP": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RYJSP": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RVVSP": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RYYSP": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "RYYP": {"status":"ACTIVE","allowed":["300/300V"],"source":"V29.1 M4"},
    "YJV": {"status":"ACTIVE","allowed":["0.6/1kV"],"source":"V29.1 M4 low-voltage power cable rule"},
    "YJY": {"status":"ACTIVE","allowed":["0.6/1kV"],"source":"V29.1 M4 low-voltage power cable rule"},
    "VV": {"status":"ACTIVE","allowed":["0.6/1kV"],"source":"V29.1 M4 low-voltage power cable rule"},
    "YJV22": {"status":"ACTIVE","allowed":["0.6/1kV"],"source":"V29.1 M4"},
    "YJY23": {"status":"ACTIVE","allowed":["0.6/1kV"],"source":"V29.1 M4"},
    "CONTROL": {"status":"ACTIVE","allowed":["450/750V"],"source":"V29.1 M4 control cable rule"},
    "MINERAL": {"status":"ACTIVE","allowed":["0.6/1kV"],"source":"V29.1 M4"},
    "PV1-F": {"status":"PROJECT_OR_SERIES","allowed":[],"source":"V29.1 M4: series and project DC voltage must be explicit"},
    "CAT6": {"status":"NO_VOLTAGE_REQUIRED","allowed":[],"source":"V29.1 M4 low-voltage/data rule"},
    "CAT5E": {"status":"NO_VOLTAGE_REQUIRED","allowed":[],"source":"V29.1 M4 low-voltage/data rule"},
}

VOLTAGE_PATTERN = re.compile(
    r"(?<![A-Z0-9])(?:0\.6/1|1\.8/3|3\.6/6|6/10|8\.7/15|12/20|18/30|"
    r"300/300|300/500|450/750|600/1000)\s*k?v|DC\s*\d+\s*V", re.I)
SECTION_PATTERN = re.compile(r"(?:\d+\s*[×xX*]\s*)?(\d+(?:\.\d+)?)\s*(?:mm²)?(?=$|[+\s])", re.I)

def _strip_prefix(text: str) -> str:
    text = text.upper().replace("*", "×").replace("X", "×")
    return re.sub(r"^(?:WDZ(?:BN|CN|AN|B|C|N)?|WDU(?:Z|B|C|N)?|ZC|ZB|ZA|ZR|WD)-?", "", text)

def identify_voltage_family(model: str) -> str | None:
    text = _strip_prefix(str(model or "").strip())
    # Remove class/fire-performance tokens that can precede the voltage.
    text = re.sub(r"^(?:B1|B2)-", "", text)
    families = [x for x in VOLTAGE_MATRIX if x not in {"CONTROL","MINERAL","PV1-F","CAT6","CAT5E"}]
    for family in sorted(families, key=len, reverse=True):
        if re.match(rf"^{re.escape(family)}(?=[\s\-×0-9]|$)", text):
            return family
    if re.match(r"^(?:K[ VY][VY]|KYJY|KYJYP|KYJYR|KYJYRP)(?=[\s\-×0-9]|$)", text):
        return "CONTROL"
    if re.match(r"^(?:BBTRZ|BTTRZ|YTTW|NG-A)(?=[\s\-×0-9]|$)", text):
        return "MINERAL"
    for family in ("PV1-F","CAT6","CAT5E"):
        if re.match(rf"^{re.escape(family)}(?=[\s\-×0-9]|$)", text):
            return family
    return None

def _section(model: str) -> str | None:
    # Take the final numeric section after the core expression; for single-core
    # wires this is the conductor section. For threshold rule, multi-core cable
    # families should not be routed here unless their rule explicitly says so.
    matches = re.findall(r"(?:×|\*)\s*(\d+(?:\.\d+)?)", model)
    if matches:
        return matches[-1]
    m = re.search(r"-(\d+(?:\.\d+)?)(?:\s|$)", model)
    return m.group(1) if m else None

def _norm_voltage(token: str) -> str:
    token = re.sub(r"\s+", "", token).upper()
    token = token.replace("KV", "kV").replace("V", "V")
    if token.startswith("DC"):
        return "DC" + token[2:].replace("V", "") + "V"
    if token.endswith("KV"):
        return token[:-2] + "kV"
    return token

def validate_voltage_matrix(rows: list[dict], *, source_rows: list[dict] | None = None) -> dict:
    from decimal import Decimal, InvalidOperation
    findings, checks = [], []
    for row in rows:
        model = str(row.get("model", ""))
        family = identify_voltage_family(model)
        if family is None:
            continue
        rule = VOLTAGE_MATRIX[family]
        voltage_match = VOLTAGE_PATTERN.search(model)
        actual = _norm_voltage(voltage_match.group(0)) if voltage_match else None
        if rule["status"] == "NO_VOLTAGE_REQUIRED":
            finding = None
            expected = None
        elif rule["status"] == "PROJECT_OR_SERIES":
            finding = {"code":"VOLTAGE_EVIDENCE_MISSING","severity":"HOLD","model":model,"family":family,
                       "message":"Series/project DC voltage evidence is required; do not infer."}
            expected = None
        elif rule.get("kind") == "SECTION_THRESHOLD":
            section = _section(model)
            if section is None:
                expected = None
                finding = {"code":"VOLTAGE_SECTION_UNRESOLVED","severity":"HOLD","model":model,"family":family,
                           "message":"Section is required to select the prompt-defined voltage threshold."}
            else:
                try:
                    s = Decimal(section)
                    expected = "300/500V" if s <= Decimal("1.0") else ("450/750V" if s >= Decimal("1.5") else None)
                except InvalidOperation:
                    expected = None
                if expected is None:
                    finding = {"code":"VOLTAGE_THRESHOLD_GAP","severity":"HOLD","model":model,"family":family,
                               "section":section,"message":"Prompt defines no default for the section interval between 1.0 and 1.5."}
                elif not actual:
                    finding = {"code":"VOLTAGE_MISSING","severity":"BLOCK","model":model,"family":family,"expected":expected}
                elif actual.upper() != expected.upper():
                    finding = {"code":"VOLTAGE_MISMATCH","severity":"BLOCK","model":model,"family":family,"actual":actual,"expected":expected}
                else:
                    finding = None
        elif not actual:
            expected = rule["allowed"][0]
            finding = {"code":"VOLTAGE_MISSING","severity":"BLOCK","model":model,"family":family,"expected":expected}
        elif actual.upper() not in {x.upper() for x in rule["allowed"]}:
            expected = rule["allowed"]
            finding = {"code":"VOLTAGE_MISMATCH","severity":"BLOCK","model":model,"family":family,"actual":actual,"allowed":expected}
        else:
            expected, finding = rule["allowed"][0], None
        checks.append({"model":model,"family":family,"actual":actual,"expected":expected,
                       "status":"PASS" if finding is None else finding["severity"],"source":rule.get("source")})
        if finding:
            findings.append(finding)
    return {"status":"PASS" if not findings else "BLOCK","checks":checks,"findings":findings,
            "matrix_version":"V30.1-VOLTAGE-1.1","checked_count":len(checks)}
