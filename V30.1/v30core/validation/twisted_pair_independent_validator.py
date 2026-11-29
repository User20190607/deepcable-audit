"""Independent audit for the two 4-core twisted-pair rules.

This module does not import the deterministic transformation modules.
It reconstructs the expected model structure and quantity from source records.
"""
from __future__ import annotations
import re
from decimal import Decimal, InvalidOperation

_FAMILY = re.compile(r"(?<![A-Z0-9])(RVS|RYJS|RYS)(?=[\s-])", re.I)
_SOURCE_TAIL = re.compile(r"(?P<count>\d+)\s*[×xX*]\s*(?P<section>\d+(?:\.\d+)?)\s*$")
_OUTPUT_TAIL = re.compile(r"(?P<count>\d+)\s*[×xX*]\s*(?P<section>\d+(?:\.\d+)?)\s*$")


def _decimal(value):
    try:
        result = Decimal(str(value))
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def audit_four_core_twisted_pairs_independently(source_rows, aggregated_rows):
    findings = []
    output_by_source = {}
    for group in aggregated_rows:
        for source in group.get("source_rows", []):
            rid = str(source.get("row_id", ""))
            output_by_source.setdefault(rid, []).append((group, source))

    for source in source_rows:
        raw = str(source.get("raw_model", "")).strip()
        family_match = _FAMILY.search(raw.upper())
        if not family_match:
            continue
        family = family_match.group(1).upper()
        tail = _SOURCE_TAIL.search(raw)
        if not tail or int(tail.group("count")) != 4:
            continue
        section = _decimal(tail.group("section"))
        rid = str(source.get("row_id", ""))
        links = output_by_source.get(rid, [])
        if section is None or len(links) != 1:
            findings.append({"code":"INDEPENDENT_TWISTED_SOURCE_LINEAGE_INVALID",
                             "severity":"BLOCK","source_row_id":rid,"raw_model":raw})
            continue
        group, source_link = links[0]
        output_model = str(group.get("model", ""))
        out_family = _FAMILY.search(output_model.upper())
        out_tail = _OUTPUT_TAIL.search(output_model)
        output_expression = output_model.rsplit(" ", 1)[-1].replace("x", "×").replace("X", "×").replace("*", "×")
        expected_expression = "2×" + str(section)
        if (not out_family or out_family.group(1).upper() != family or
                not out_tail or int(out_tail.group("count")) != 2 or
                _decimal(out_tail.group("section")) != section or
                output_expression != expected_expression or "+" in output_model):
            findings.append({
                "code":"INDEPENDENT_TWISTED_MODEL_STRUCTURE_INVALID",
                "severity":"BLOCK","rule_id":"CABLE-TWISTED-4CORE-MODEL-001",
                "source_row_id":rid,"raw_model":raw,"actual_model":output_model,
                "expected_family":family,"expected_structure":f"2×{section}",
            })

        before = _decimal(source.get("quantity_before_twisted_pair_multiplier"))
        after = _decimal(source.get("quantity"))
        linked_after = _decimal(source_link.get("quantity_after_conversion"))
        if before is None or after is None or linked_after is None or before * Decimal("2") != after or after != linked_after:
            findings.append({
                "code":"INDEPENDENT_TWISTED_QUANTITY_MULTIPLIER_INVALID",
                "severity":"BLOCK","rule_id":"CABLE-TWISTED-4CORE-QUANTITY-002",
                "source_row_id":rid,"raw_model":raw,
                "quantity_before_multiplier":str(before),
                "expected_factor":"2","actual_quantity":str(after),
                "linked_output_quantity":str(linked_after),
            })
    return findings
