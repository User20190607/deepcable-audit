"""Global audit enforcing separation of model and quantity transformations.

The validator checks transformation audit contracts and source-to-output lineage.
It does not call either transformation implementation.
"""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
from typing import Any

SEPARATION_RULES = {
    "MODEL-QUANTITY-SEPARATION-001": {
        "rule_id": "MODEL-QUANTITY-SEPARATION-001",
        "kind": "GLOBAL_TRANSFORMATION_FIELD_ISOLATION",
        "status": "active",
    }
}

_MODEL_FORBIDDEN = {"quantity", "quantity_before", "quantity_after", "factor", "multiplier"}
_QUANTITY_FORBIDDEN = {"model", "normalized_model", "family", "section", "product"}


def _decimal(value: Any):
    try:
        result = Decimal(str(value))
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_model_quantity_separation(source_rows: list[dict[str, Any]],
                                       aggregated_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings = []
    links: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {}
    for group in aggregated_rows:
        for link in group.get("source_rows", []):
            links.setdefault(str(link.get("row_id", "")), []).append((group, link))

    for row in source_rows:
        row_id = str(row.get("row_id", ""))
        model_audit = row.get("model_rule_audit")
        quantity_audit = row.get("quantity_rule_audit")
        if not isinstance(model_audit, dict) or not isinstance(quantity_audit, dict):
            findings.append({"code": "MODEL_QUANTITY_AUDIT_MISSING", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})
            continue
        if _MODEL_FORBIDDEN.intersection(model_audit):
            findings.append({"code": "MODEL_RULE_MUTATES_QUANTITY_FIELD", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})
        if _QUANTITY_FORBIDDEN.intersection(quantity_audit):
            findings.append({"code": "QUANTITY_RULE_MUTATES_MODEL_FIELD", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})

        before = _decimal(quantity_audit.get("before"))
        after = _decimal(quantity_audit.get("after"))
        factor = _decimal(quantity_audit.get("factor"))
        if before is None or after is None or factor is None or before * factor != after:
            findings.append({"code": "QUANTITY_TRANSFORM_ARITHMETIC_INVALID", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})
        if bool(model_audit.get("applied")) != bool(quantity_audit.get("applied")):
            findings.append({"code": "MODEL_QUANTITY_RULE_SCOPE_MISMATCH", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})
        if bool(model_audit.get("applied")) and quantity_audit.get("rule_id") != "CABLE-TWISTED-4CORE-QUANTITY-002":
            findings.append({"code": "QUANTITY_RULE_ID_MISMATCH", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})

        row_links = links.get(row_id, [])
        if len(row_links) != 1:
            findings.append({"code": "MODEL_QUANTITY_SOURCE_LINEAGE_INVALID", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id,
                             "link_count": len(row_links)})
            continue
        group, link = row_links[0]
        if link.get("normalized_model") != group.get("model"):
            findings.append({"code": "MODEL_TRANSFORM_LINEAGE_MISMATCH", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})
        linked_quantity = _decimal(link.get("quantity_after_conversion"))
        if linked_quantity is None or linked_quantity != after:
            findings.append({"code": "QUANTITY_TRANSFORM_LINEAGE_MISMATCH", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})
        if link.get("model_rule_audit") != model_audit or link.get("quantity_rule_audit") != quantity_audit:
            findings.append({"code": "TRANSFORM_AUDIT_LINEAGE_MISMATCH", "severity": "BLOCK",
                             "rule_id": "MODEL-QUANTITY-SEPARATION-001", "source_row_id": row_id})
    return findings
