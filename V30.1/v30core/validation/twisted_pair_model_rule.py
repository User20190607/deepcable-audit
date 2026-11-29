"""Deterministic rule: represent 4-core RVS/RYJS/RYS as one 2-core twisted-pair cable.

This rule changes only the displayed model structure. Quantity conversion is
implemented separately in twisted_pair_quantity_rule.py.
"""
from __future__ import annotations

TARGET_FAMILIES = frozenset({"RVS", "RYJS", "RYS"})
TWISTED_PAIR_RULES = {
    "CABLE-TWISTED-4CORE-MODEL-001": {
        "rule_id": "CABLE-TWISTED-4CORE-MODEL-001",
        "kind": "TWISTED_PAIR_MODEL_STRUCTURE",
        "status": "active",
    },
    "CABLE-TWISTED-4CORE-QUANTITY-002": {
        "rule_id": "CABLE-TWISTED-4CORE-QUANTITY-002",
        "kind": "TWISTED_PAIR_QUANTITY_MULTIPLIER",
        "status": "active",
    },
}


def normalize_four_core_twisted_model(ast):
    """Change 4×S to 2×S for the three user-confirmed twisted-pair families."""
    if ast.product not in TARGET_FAMILIES or len(ast.components) != 1:
        return {"applied": False, "rule_id": "CABLE-TWISTED-4CORE-MODEL-001"}
    component = ast.components[0]
    if component.cores != 4:
        return {"applied": False, "rule_id": "CABLE-TWISTED-4CORE-MODEL-001"}
    original = f"4×{component.section}"
    component.cores = 2
    return {
        "applied": True,
        "rule_id": "CABLE-TWISTED-4CORE-MODEL-001",
        "family": ast.product,
        "source_structure": original,
        "normalized_structure": f"2×{component.section}",
        "source_core_count": 4,
        "normalized_core_count": 2,
        "section": str(component.section),
    }
