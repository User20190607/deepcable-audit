"""Integrity audit for the evidence-backed V30.1 adjudicated golden corpus."""
from __future__ import annotations
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


def default_golden_root() -> Path:
    return Path(__file__).resolve().parents[2] / "datasets" / "golden"


def audit_golden_dataset(root: str | Path | None = None) -> dict[str, Any]:
    base = Path(root) if root else default_golden_root()
    findings: list[dict[str, Any]] = []
    manifest_path = base / "sources" / "manifest.json"
    cases_dir = base / "cases" / "adjudicated"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status":"BLOCK","findings":[{"code":"GOLDEN_MANIFEST_INVALID","detail":str(exc)}]}

    sources = manifest.get("sources", [])
    source_ids = [str(x.get("source_id", "")) for x in sources]
    duplicates = sorted({sid for sid in source_ids if sid and source_ids.count(sid) > 1})
    if duplicates:
        findings.append({"code":"GOLDEN_SOURCE_ID_DUPLICATE","source_ids":duplicates})

    cases = sorted(cases_dir.glob("*.json")) if cases_dir.exists() else []
    if not cases:
        findings.append({"code":"GOLDEN_ADJUDICATED_CASES_MISSING"})

    regression_case_count = 0
    regression_path = base / "regression" / "auxiliary_section_pen_npe.json"
    try:
        regression = json.loads(regression_path.read_text(encoding="utf-8"))
        regression_cases = regression.get("cases", [])
        regression_ids = [str(x.get("case_id", "")) for x in regression_cases]
        if len(regression_ids) != len(set(regression_ids)):
            findings.append({"code":"GOLDEN_REGRESSION_CASE_ID_DUPLICATE"})
        statuses = {str(x.get("expected_status")) for x in regression_cases}
        if not {"PASS", "BLOCK", "WARN", "HOLD"}.issubset(statuses):
            findings.append({"code":"GOLDEN_REGRESSION_STATUS_COVERAGE_INCOMPLETE"})
        for item in regression_cases:
            if not item.get("model") or item.get("expected_status") not in {"PASS", "BLOCK", "WARN", "HOLD"}:
                findings.append({"code":"GOLDEN_REGRESSION_CASE_INVALID", "case_id":item.get("case_id")})
        regression_case_count = len(regression_cases)
        if regression_case_count < 6:
            findings.append({"code":"GOLDEN_REGRESSION_CASES_INSUFFICIENT"})
    except (OSError, json.JSONDecodeError) as exc:
        findings.append({"code":"GOLDEN_AUXILIARY_REGRESSION_DATASET_INVALID", "detail":str(exc)})
    twisted_pair_regression_case_count = 0
    twisted_pair_path = base / "regression" / "twisted_pair_4core.json"
    try:
        twisted_pair = json.loads(twisted_pair_path.read_text(encoding="utf-8"))
        twisted_cases = twisted_pair.get("cases", [])
        twisted_ids = [str(x.get("case_id", "")) for x in twisted_cases]
        if len(twisted_ids) != len(set(twisted_ids)):
            findings.append({"code":"GOLDEN_TWISTED_PAIR_CASE_ID_DUPLICATE"})
        for item in twisted_cases:
            required = ("case_id", "raw_model", "quantity", "unit", "expected_model", "expected_quantity", "expected_model_rule", "expected_quantity_factor")
            if any(key not in item for key in required):
                findings.append({"code":"GOLDEN_TWISTED_PAIR_CASE_INVALID", "case_id":item.get("case_id")})
                continue
            if "2×2×" in str(item.get("expected_model", "")):
                findings.append({"code":"GOLDEN_TWISTED_PAIR_NESTED_MODEL_FORBIDDEN", "case_id":item.get("case_id")})
            try:
                Decimal(str(item["quantity"]))
                Decimal(str(item["expected_quantity"]))
                if str(item["expected_quantity_factor"]) not in {"1", "2"}:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                findings.append({"code":"GOLDEN_TWISTED_PAIR_QUANTITY_INVALID", "case_id":item.get("case_id")})
        twisted_pair_regression_case_count = len(twisted_cases)
        if twisted_pair_regression_case_count < 4:
            findings.append({"code":"GOLDEN_TWISTED_PAIR_CASES_INSUFFICIENT"})
    except (OSError, json.JSONDecodeError) as exc:
        findings.append({"code":"GOLDEN_TWISTED_PAIR_DATASET_INVALID", "detail":str(exc)})

    quantity_evidence_regression_case_count = 0
    quantity_evidence_path = base / "regression" / "quantity_evidence.json"
    try:
        quantity_evidence_data = json.loads(quantity_evidence_path.read_text(encoding="utf-8"))
        quantity_cases = quantity_evidence_data.get("cases", [])
        quantity_ids = [str(x.get("case_id", "")) for x in quantity_cases]
        if len(quantity_ids) != len(set(quantity_ids)):
            findings.append({"code":"GOLDEN_QUANTITY_EVIDENCE_CASE_ID_DUPLICATE"})
        for item in quantity_cases:
            try:
                parts = [Decimal(str(v)) for v in item["components"]]
                stated = Decimal(str(item["stated_total"]))
                source_total = Decimal(str(item["source_quantity"]))
                if not parts or any((not v.is_finite()) or v < 0 for v in parts) or not stated.is_finite() or not source_total.is_finite():
                    raise InvalidOperation
                actual = sum(parts, Decimal("0"))
                expected = "PASS" if actual == stated == source_total else "BLOCK"
                if item.get("expected_status") != expected:
                    findings.append({"code":"GOLDEN_QUANTITY_EVIDENCE_EXPECTATION_MISMATCH","case_id":item.get("case_id"),"actual":expected,"expected":item.get("expected_status")})
            except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
                findings.append({"code":"GOLDEN_QUANTITY_EVIDENCE_CASE_INVALID","case_id":item.get("case_id"),"detail":str(exc)})
        quantity_evidence_regression_case_count = len(quantity_cases)
        if quantity_evidence_regression_case_count < 4:
            findings.append({"code":"GOLDEN_QUANTITY_EVIDENCE_CASES_INSUFFICIENT"})
    except (OSError, json.JSONDecodeError) as exc:
        findings.append({"code":"GOLDEN_QUANTITY_EVIDENCE_DATASET_INVALID","detail":str(exc)})

    checked_cases = []
    for case_path in cases:
        try:
            case = json.loads(case_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            findings.append({"code":"GOLDEN_CASE_INVALID","file":case_path.name,"detail":str(exc)})
            continue
        case_id = case.get("case_id", case_path.stem)
        source = case.get("source", {})
        adjudication = case.get("adjudication", {})
        labels = case.get("labels", {})
        source_hash = str(source.get("source_sha256", ""))
        if adjudication.get("status") != "ADJUDICATED":
            findings.append({"code":"GOLDEN_CASE_NOT_ADJUDICATED","case_id":case_id})
        if adjudication.get("authority") not in {"USER_EXPLICIT","USER_CONFIRMED","CONTRACT","DRAWING","STANDARD_EVIDENCE"}:
            findings.append({"code":"GOLDEN_CASE_AUTHORITY_MISSING","case_id":case_id})
        if not adjudication.get("decision_message_ids"):
            findings.append({"code":"GOLDEN_DECISION_TRACE_MISSING","case_id":case_id})
        if not re.fullmatch(r"[0-9a-fA-F]{64}", source_hash):
            findings.append({"code":"GOLDEN_SOURCE_HASH_INVALID","case_id":case_id})
        manifest_matches = [x for x in sources
                            if x.get("file_name") == source.get("source_file")
                            and x.get("sha256") == source_hash]
        if not manifest_matches:
            findings.append({"code":"GOLDEN_SOURCE_NOT_IN_MANIFEST","case_id":case_id})
        elif not any(x.get("adjudication_status") == "ADJUDICATED"
                     and x.get("adjudicated_case_id") == case_id for x in manifest_matches):
            findings.append({"code":"GOLDEN_MANIFEST_ADJUDICATION_DRIFT","case_id":case_id})

        source_rows = case.get("input", {}).get("source_rows", [])
        if not source_rows:
            findings.append({"code":"GOLDEN_SOURCE_ROWS_MISSING","case_id":case_id})
        row_ids = [str(x.get("row")) for x in source_rows]
        if len(row_ids) != len(set(row_ids)):
            findings.append({"code":"GOLDEN_SOURCE_ROW_DUPLICATE","case_id":case_id})

        output_rows = labels.get("expected_standardized_rows")
        if not isinstance(output_rows, list) or not output_rows:
            findings.append({"code":"GOLDEN_EXPECTED_OUTPUT_MISSING","case_id":case_id})
            output_rows = []
        keys = [(str(x.get("model")), str(x.get("unit"))) for x in output_rows]
        if len(keys) != len(set(keys)):
            findings.append({"code":"GOLDEN_OUTPUT_NOT_CANONICAL","case_id":case_id})
        totals: dict[str, Decimal] = {}
        try:
            for row in output_rows:
                unit = str(row["unit"])
                quantity = Decimal(str(row["quantity"]))
                if not quantity.is_finite() or quantity < 0:
                    raise InvalidOperation
                totals[unit] = totals.get(unit, Decimal("0")) + quantity
            expected_totals = labels.get("expected_quantity_by_unit", {})
            normalized = {unit: str(value) for unit, value in totals.items()}
            expected_normalized = {str(k): str(Decimal(str(v))) for k, v in expected_totals.items()}
            if normalized != expected_normalized:
                findings.append({"code":"GOLDEN_QUANTITY_TOTAL_MISMATCH","case_id":case_id,
                                 "actual":normalized,"expected":expected_normalized})
        except (KeyError, InvalidOperation, ValueError) as exc:
            findings.append({"code":"GOLDEN_QUANTITY_INVALID","case_id":case_id,"detail":str(exc)})

        checked_cases.append({"case_id":case_id,"source_row_count":len(source_rows),
                              "output_row_count":len(output_rows),"quantity_by_unit":
                              {k:str(v) for k,v in totals.items()}})
    return {"status":"PASS" if not findings else "BLOCK","findings":findings,
            "source_count":len(sources),"case_count":len(checked_cases),
            "auxiliary_regression_case_count":regression_case_count,
            "twisted_pair_regression_case_count":twisted_pair_regression_case_count,
            "quantity_evidence_regression_case_count":quantity_evidence_regression_case_count,
            "checked_cases":checked_cases}
