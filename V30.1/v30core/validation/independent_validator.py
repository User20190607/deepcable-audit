"""Independent cable-output validator.

Intentionally does not import the production parser/normalizer. It checks the
serialized result against explicit policy data to reduce correlated omissions.
"""
from __future__ import annotations
import re
from .rule_coverage import PREFIX_RULES, identify_family


def validate_prefixes_independently(source_rows: list[dict],
                                    output_rows: list[dict]) -> list[dict]:
    findings = []
    coverage = {x["family"]: x for x in __import__(
        "v30core.validation.rule_coverage", fromlist=["evaluate_rule_coverage"]
    ).evaluate_rule_coverage(source_rows, output_rows)["checks"]}
    for row in source_rows:
        raw = str(row.get("model", row.get("raw_model", ""))).strip().upper()
        row_id = str(row.get("row_id", ""))
        yje_match = re.match(r"^(?:(?P<prefix>WDZ[A-Z0-9]*|WDU[A-Z0-9]*|N|ZA|ZAN|ZB|ZC|ZR|ZCN|ZBN|ZDN)-)?YJE(?=-|\\s|$)", raw)
        if yje_match:
            source_prefix = yje_match.group("prefix")
            prefix_map = {None: "WDZ-", "N": "WDZN-", "ZA": "WDZA-", "ZAN": "WDZAN-", "ZB": "WDZB-", "ZC": "WDZC-", "ZR": "WDZR-", "ZCN": "WDZCN-", "ZBN": "WDZBN-", "ZDN": "WDZDN-"}
            required = source_prefix + "-" if source_prefix and source_prefix.startswith(("WDZ", "WDU")) else prefix_map.get(source_prefix)
            expected = (required or "") + "YJY"
            matching = [out for out in output_rows if row_id and row_id in [str(x) for x in out.get("source_row_ids", [])]]
            if not required or not matching or any(not str(out.get("model", "")).strip().upper().startswith(expected) for out in matching):
                findings.append({"code": "INDEPENDENT_MODEL_MAPPING_FAILED", "severity": "BLOCK", "source_row_id": row.get("row_id"), "raw_model": raw, "expected_prefix": expected, "message": f"Authorized YJE mapping must emit {expected} with source-grade prefix completion"})
            continue
        control_match = re.match(r"^(?P<prefix>WDZ(?:[ABCD])?N?)-(?P<product>KYJVP2-22|KYJV22|KYJV32|KYJVP2|KYJVP3|KYJVP4|KYJVP|KYJV)(?=-|\\s|$)", raw)
        if control_match:
            prefix, product = control_match.group("prefix"), control_match.group("product")
            control_map = {"KYJVP2-22":"KYJYP2-23","KYJV22":"KYJY23","KYJV32":"KYJY33","KYJVP2":"KYJYP2","KYJVP3":"KYJYP3","KYJVP4":"KYJYP4","KYJVP":"KYJYP","KYJV":"KYJY"}
            allowed_prefixes = {"KYJV": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}, "KYJVP": {"WDZA","WDZB","WDZC"}, "KYJVP2": {"WDZA","WDZB","WDZC"}, "KYJVP3": {"WDZA"}, "KYJVP4": {"WDZA"}, "KYJV22": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}, "KYJV32": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}, "KYJVP2-22": {"WDZ","WDZA","WDZB","WDZC","WDZD","WDZN","WDZAN","WDZBN","WDZCN","WDZDN"}}
            if prefix not in allowed_prefixes[product]:
                continue
            expected = f"{prefix}-{control_map[product]}"
            matching = [out for out in output_rows if row_id and row_id in [str(x) for x in out.get("source_row_ids", [])]]
            if not matching or any(not str(out.get("model", "")).strip().upper().startswith(expected) for out in matching):
                findings.append({"code":"INDEPENDENT_CONTROL_MAPPING_FAILED","severity":"BLOCK","source_row_id":row.get("row_id"),"raw_model":raw,"expected_prefix":expected,"message":f"Authorized material-exclusion mapping must preserve prefix and structure as {expected}"})
            continue
        mapping_match = re.match(r"^(?P<prefix>WDZ(?:AN|A|N|B)?)-YJV(?P<armor>22|23|32|33|62|63|72|73)?(?=-|\\s|$)", raw)
        if mapping_match:
            prefix = mapping_match.group("prefix")
            armor = mapping_match.group("armor") or ""
            if armor == "22":
                armor = "23"
            expected = f"{prefix}-YJY{armor}"
            matching = [out for out in output_rows if row_id and row_id in [str(x) for x in out.get("source_row_ids", [])]]
            if not matching or any(not str(out.get("model", "")).strip().upper().startswith(expected) for out in matching):
                findings.append({"code": "INDEPENDENT_MODEL_MAPPING_FAILED", "severity": "BLOCK",
                    "source_row_id": row.get("row_id"), "raw_model": raw, "expected_prefix": expected,
                    "message": f"Authorized power-cable mapping must emit {expected}; control-cable families are excluded"})
            continue
        family = identify_family(raw)
        if family not in PREFIX_RULES:
            continue
        if family == "YJY":
            match = re.match(r"^(?:(?P<prefix>[A-Z0-9]+)-)?YJY", str(raw).strip().upper())
            source_prefix = match.group("prefix") if match else None
            independent_map = {None: "WDZ-", "N": "WDZN-", "ZA": "WDZA-", "ZAN": "WDZAN-", "ZB": "WDZB-", "ZC": "WDZC-"}
            required = source_prefix + "-" if source_prefix and source_prefix.startswith(("WDZ", "WDU")) else independent_map.get(source_prefix)
            rid = str(row.get("row_id", ""))
            matching = [out for out in output_rows if rid and rid in [str(x) for x in out.get("source_row_ids", [])]]
            if not required or not matching or any(not str(out.get("model", "")).strip().upper().startswith(required) for out in matching):
                findings.append({"code": "INDEPENDENT_PREFIX_AUDIT_FAILED", "severity": "BLOCK",
                    "source_row_id": row.get("row_id"), "family": family, "raw_model": raw,
                    "required_prefix": required, "message": f"YJY must retain source grade and receive matching prefix {required}"})
            continue
        check = coverage.get(family)
        if not check or check["status"] != "PASS":
            findings.append({"code": "INDEPENDENT_PREFIX_AUDIT_FAILED", "severity": "BLOCK",
                "source_row_id": row.get("row_id"), "family": family, "raw_model": raw,
                "message": f"{family} must be emitted with WDZ- prefix"})
    return findings


def validate_required_structure(model: str) -> list[dict]:
    """Check explicit pair notation for RYSP/RYYSP output without production parser."""
    text = str(model or "").upper().replace("*", "×").replace("X", "×")
    family = identify_family(text)
    if family in {"RYSP", "RYYSP"}:
        # Required output grammar: ... 1×2×section (optionally after voltage token).
        if not re.search(r"\b1×2×\d+(?:\.\d+)?$", text):
            return [{"code": "PAIR_STRUCTURE_NOT_CANONICAL", "severity": "BLOCK",
                     "model": model, "message": "RYSP/RYYSP requires 1×2×截面"}]
    return []
