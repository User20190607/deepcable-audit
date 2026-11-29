"""Reverse audit from every source row to serialized aggregated output."""
from __future__ import annotations
from collections import Counter
from decimal import Decimal, InvalidOperation


def reverse_audit(source_rows: list[dict], output_rows: list[dict]) -> dict:
    findings = []
    seen = Counter()
    source_by_id = {str(x["row_id"]): x for x in source_rows}
    output_total_by_id = {}
    for out in output_rows:
        ids = [str(x) for x in out.get("source_row_ids", [])]
        try:
            q = Decimal(str(out["quantity"]))
        except (KeyError, InvalidOperation):
            findings.append({"code": "OUTPUT_QUANTITY_INVALID", "severity": "BLOCK"})
            continue
        if not q.is_finite():
            findings.append({"code": "OUTPUT_QUANTITY_INVALID", "severity": "BLOCK"})
            continue
        if not ids:
            findings.append({"code": "OUTPUT_LINEAGE_MISSING", "severity": "BLOCK",
                             "model": out.get("model")})
        for rid in ids:
            seen[rid] += 1
            output_total_by_id[rid] = output_total_by_id.get(rid, Decimal("0"))
        if ids:
            # Aggregated output quantity is checked against the sum of its linked source rows.
            try:
                expected = sum((Decimal(str(source_by_id[rid]["quantity"])) for rid in ids),
                               Decimal("0"))
            except (KeyError, InvalidOperation):
                findings.append({"code": "SOURCE_LINEAGE_UNKNOWN", "severity": "BLOCK",
                                 "source_row_ids": ids})
                continue
            if expected != q:
                findings.append({"code": "AGGREGATE_QUANTITY_MISMATCH", "severity": "BLOCK",
                                 "model": out.get("model"), "expected": str(expected),
                                 "actual": str(q), "source_row_ids": ids})
    for rid in source_by_id:
        if seen[rid] != 1:
            findings.append({"code": "SOURCE_ROW_NOT_MAPPED_EXACTLY_ONCE",
                             "severity": "BLOCK", "source_row_id": rid,
                             "mapping_count": seen[rid]})
    for rid in seen:
        if rid not in source_by_id:
            findings.append({"code": "UNKNOWN_SOURCE_ROW_REFERENCE", "severity": "BLOCK",
                             "source_row_id": rid})
    return {"status": "PASS" if not findings else "BLOCK", "findings": findings,
            "source_row_count": len(source_rows), "output_row_count": len(output_rows)}
