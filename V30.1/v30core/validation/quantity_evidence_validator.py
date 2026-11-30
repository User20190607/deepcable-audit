"""Deterministic Decimal audit of source quantity calculation evidence."""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
from typing import Any

QUANTITY_EVIDENCE_RULES = {
    "QUANTITY-EVIDENCE-AUDIT-001": {
        "rule_id": "QUANTITY-EVIDENCE-AUDIT-001",
        "kind": "SOURCE_QUANTITY_BREAKDOWN_RECONCILIATION",
        "status": "active",
    }
}


def _d(value: Any):
    try:
        x = Decimal(str(value))
        return x if x.is_finite() else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def validate_quantity_evidence(source_rows: list[dict[str, Any]],
                                aggregated_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings = []
    linked: dict[str, list[dict[str, Any]]] = {}
    for group in aggregated_rows:
        for link in group.get("source_rows", []):
            linked.setdefault(str(link.get("row_id", "")), []).append(link)

    for row in source_rows:
        rid = str(row.get("row_id", ""))
        required = bool(row.get("quantity_evidence_required"))
        evidence = row.get("quantity_evidence")
        if not evidence:
            if required:
                findings.append({"code":"QUANTITY_EVIDENCE_MISSING","severity":"HOLD",
                                 "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid})
            continue
        if not isinstance(evidence, dict) or evidence.get("operator") != "sum":
            findings.append({"code":"QUANTITY_EVIDENCE_SCHEMA_INVALID","severity":"HOLD",
                             "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid})
            continue
        components = evidence.get("components")
        if not isinstance(components, list) or not components:
            findings.append({"code":"QUANTITY_EVIDENCE_COMPONENTS_MISSING","severity":"HOLD",
                             "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid})
            continue
        values = [_d(x) for x in components]
        stated = _d(evidence.get("stated_total"))
        original = _d(row.get("original_quantity"))
        if any(x is None or x < 0 for x in values) or stated is None or original is None:
            findings.append({"code":"QUANTITY_EVIDENCE_NUMBER_INVALID","severity":"HOLD",
                             "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid})
            continue
        calculated = sum(values, Decimal("0"))
        if calculated != stated:
            findings.append({"code":"QUANTITY_EVIDENCE_SUM_MISMATCH","severity":"BLOCK",
                             "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid,
                             "components_total":str(calculated),"stated_total":str(stated)})
        if stated != original:
            findings.append({"code":"QUANTITY_EVIDENCE_SOURCE_QUANTITY_MISMATCH","severity":"BLOCK",
                             "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid,
                             "evidence_total":str(stated),"source_quantity":str(original)})
        if evidence.get("unit") and str(evidence["unit"]) != str(row.get("original_unit")):
            findings.append({"code":"QUANTITY_EVIDENCE_UNIT_MISMATCH","severity":"BLOCK",
                             "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid})
        row_links = linked.get(rid, [])
        if len(row_links) != 1 or row_links[0].get("quantity_evidence") != evidence:
            findings.append({"code":"QUANTITY_EVIDENCE_LINEAGE_INVALID","severity":"BLOCK",
                             "rule_id":"QUANTITY-EVIDENCE-AUDIT-001","source_row_id":rid,
                             "link_count":len(row_links)})
    return findings
