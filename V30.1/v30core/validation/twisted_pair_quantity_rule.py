"""Deterministic quantity rule, deliberately separate from model formatting."""
from __future__ import annotations
from decimal import Decimal


def apply_four_core_twisted_quantity(quantity: Decimal, model_audit: dict):
    """Multiply the converted engineering quantity by two only when model rule applied."""
    if not model_audit or not model_audit.get("applied"):
        return quantity, {
            "applied": False,
            "rule_id": "CABLE-TWISTED-4CORE-QUANTITY-002",
            "factor": "1",
            "before": str(quantity),
            "after": str(quantity),
        }
    before = quantity
    after = before * Decimal("2")
    return after, {
        "applied": True,
        "rule_id": "CABLE-TWISTED-4CORE-QUANTITY-002",
        "factor": "2",
        "before": str(before),
        "after": str(after),
    }
