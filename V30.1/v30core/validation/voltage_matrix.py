"""Mandatory voltage completeness matrix for V30.1.

Only explicit, evidenced family mappings may PASS. Unknown voltage rules are
HOLD, never guessed. Project-scoped exceptions must match their exact key.
"""
from __future__ import annotations
import re
from typing import Any

VOLTAGE_RE = re.compile(r"(?<![0-9])(?:0\.6/1|1\.8/3|3\.6/6|6/10|8\.7/15|12/20|18/30|300/300|300/500|450/750|600/1000)\s*k?v", re.I)

# status=ACTIVE means an evidenced value can be enforced. UNRESOLVED deliberately
# blocks release until the applicable product standard/project document is added.
VOLTAGE_MATRIX: dict[str, dict[str, Any]] = {
    "BYJ": {"status":"ACTIVE","allowed":["450/750V"],"source":"V30.1 established BYJ voltage rule; verify product-family scope against current product standard before production freeze"},
    "RYJSP": {"status":"ACTIVE","allowed":["300/300V"],"scope":"PROJECT_MAPPING","match":"RS485总线","source":"User-confirmed RS485 mapping: WDZN-RYJSP-300/300V 1×2×1"},
    "RYJS": {"status":"UNRESOLVED","allowed":[],"source":None},
    "RYS": {"status":"UNRESOLVED","allowed":[],"source":None},
    "RY": {"status":"UNRESOLVED","allowed":[],"source":None},
    "RYY": {"status":"UNRESOLVED","allowed":[],"source":None},
    "RYSP": {"status":"UNRESOLVED","allowed":[],"source":None},
    "RYYP": {"status":"UNRESOLVED","allowed":[],"source":None},
    "RYYSP": {"status":"UNRESOLVED","allowed":[],"source":None},
    "RYJY": {"status":"UNRESOLVED","allowed":[],"source":None},
}

def identify_voltage_family(model: str) -> str | None:
    text = str(model or "").upper().replace("*","×").replace("X","×")
    text = re.sub(r"^WDZ(?:BN|CN|AN|B|C|N)?-?", "", text)
    text = re.sub(r"^-", "", text)
    text = re.sub(r"^(?:B1|B2)-", "", text)
    for family in sorted(VOLTAGE_MATRIX, key=len, reverse=True):
        if re.match(rf"^{re.escape(family)}(?=[\s\-×0-9]|$)", text):
            return family
    # BYJ often carries prefix before product code and grade after it.
    if re.search(r"(?:^|-)BYJ(?:-|$)", str(model).upper()):
        return "BYJ"
    return None

def validate_voltage_matrix(rows: list[dict], *, source_rows: list[dict] | None = None) -> dict:
    findings = []
    checks = []
    for row in rows:
        model = str(row.get("model", ""))
        family = identify_voltage_family(model)
        if family is None:
            continue
        rule = VOLTAGE_MATRIX[family]
        if family == "RYJSP" and model.strip() != "WDZN-RYJSP-300/300V 1×2×1":
            findings.append({"code":"VOLTAGE_EVIDENCE_MISSING","severity":"HOLD","model":model,"family":family,"message":"The 300/300V rule is limited to the exact user-confirmed RS485 project mapping."})
            checks.append({"model":model,"family":family,"actual":None,"rule_status":"PROJECT_SCOPED","status":"HOLD"})
            continue
        match = re.search(r"(0\.6/1|1\.8/3|3\.6/6|6/10|8\.7/15|12/20|18/30|300/300|300/500|450/750|600/1000)\s*k?v", model, re.I)
        actual = (match.group(1).upper().replace("KV","") + ("kV" if "/" in match.group(1) and match.group(1) not in {"300/300","300/500","450/750"} else "V")) if match else None
        # Normalize comparable display values.
        if actual:
            actual = actual.replace("KV","kV").replace("V","V")
        if rule["status"] != "ACTIVE":
            finding = {"code":"VOLTAGE_EVIDENCE_MISSING","severity":"HOLD","model":model,"family":family,"actual":actual,"message":"No approved voltage rule/evidence for this product family; do not infer."}
        elif not actual:
            finding = {"code":"VOLTAGE_MISSING","severity":"BLOCK","model":model,"family":family,"message":"Mandatory rated-voltage field is missing."}
        else:
            allowed = rule["allowed"]
            # Compare voltage number token without unit ambiguity.
            token = match.group(1).upper()
            if token not in {x.upper().replace("KV","").replace("V","") for x in allowed}:
                finding = {"code":"VOLTAGE_MISMATCH","severity":"BLOCK","model":model,"family":family,"actual":actual,"allowed":allowed}
            else:
                finding = None
        check = {"model":model,"family":family,"actual":actual,"rule_status":rule["status"],"status":"PASS" if finding is None else finding["severity"]}
        checks.append(check)
        if finding: findings.append(finding)
    return {"status":"PASS" if not findings else "BLOCK","checks":checks,"findings":findings,
            "matrix_version":"V30.1-VOLTAGE-1.0","checked_count":len(checks)}
