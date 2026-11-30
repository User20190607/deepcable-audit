"""Independent quantity-evidence audit.

This module intentionally re-implements the arithmetic and lineage checks;
it does not import or call quantity_evidence_validator.
"""
from __future__ import annotations
from decimal import Decimal, InvalidOperation


def audit_quantity_evidence_independently(source_rows, aggregated_rows):
    issues = []
    by_source = {}
    for aggregate in aggregated_rows:
        for source_link in aggregate.get("source_rows", []):
            by_source.setdefault(str(source_link.get("row_id", "")), []).append(source_link)

    for source in source_rows:
        row_id = str(source.get("row_id", ""))
        proof = source.get("quantity_evidence")
        if not proof:
            if source.get("quantity_evidence_required") is True:
                issues.append({"code":"INDEPENDENT_QUANTITY_EVIDENCE_MISSING","severity":"HOLD",
                               "source_row_id":row_id})
            continue
        if not isinstance(proof, dict) or proof.get("operator") != "sum":
            issues.append({"code":"INDEPENDENT_QUANTITY_EVIDENCE_INVALID","severity":"HOLD",
                           "source_row_id":row_id})
            continue
        try:
            terms = [Decimal(str(v)) for v in proof["components"]]
            stated = Decimal(str(proof["stated_total"]))
            source_total = Decimal(str(source["original_quantity"]))
            if not terms or any((not v.is_finite()) or v < 0 for v in terms):
                raise InvalidOperation
            if not stated.is_finite() or not source_total.is_finite():
                raise InvalidOperation
        except (KeyError, TypeError, ValueError, InvalidOperation):
            issues.append({"code":"INDEPENDENT_QUANTITY_EVIDENCE_NUMBER_INVALID","severity":"HOLD",
                           "source_row_id":row_id})
            continue
        actual = Decimal("0")
        for term in terms:
            actual += term
        if actual != stated:
            issues.append({"code":"INDEPENDENT_QUANTITY_EVIDENCE_SUM_MISMATCH","severity":"BLOCK",
                           "source_row_id":row_id})
        if stated != source_total:
            issues.append({"code":"INDEPENDENT_QUANTITY_EVIDENCE_SOURCE_MISMATCH","severity":"BLOCK",
                           "source_row_id":row_id})
        if proof.get("unit") is not None and proof.get("unit") != source.get("original_unit"):
            issues.append({"code":"INDEPENDENT_QUANTITY_EVIDENCE_UNIT_MISMATCH","severity":"BLOCK",
                           "source_row_id":row_id})
        candidates = by_source.get(row_id, [])
        if len(candidates) != 1 or candidates[0].get("quantity_evidence") != proof:
            issues.append({"code":"INDEPENDENT_QUANTITY_EVIDENCE_LINEAGE_INVALID","severity":"BLOCK",
                           "source_row_id":row_id})
    return issues
