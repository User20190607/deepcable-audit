import unittest
from decimal import Decimal

from v30core.compat import beta2_engine_snapshot as core
from v30core.validation.twisted_pair_quantity_rule import apply_four_core_twisted_quantity
from v30core.validation.twisted_pair_model_rule import normalize_four_core_twisted_model
from v30core.validation.twisted_pair_independent_validator import audit_four_core_twisted_pairs_independently


class TwistedPairRuleSeparationTests(unittest.TestCase):
    def test_four_core_model_rule_changes_only_model_structure(self):
        cases = [
            ("WDZBN-B1-RYS-4×1.5", "WDZBN-RYS-B1-300/300V 2×1.5"),
            ("WDZCN-B1-RYJS-4×1.5", "WDZCN-RYJS-B1-300/300V 2×1.5"),
            ("WDZBN-B1-RVS-4×1.0", "WDZBN-RVS-B1-300/300V 2×1.0"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                ast = core.parse_model(raw)
                audit = normalize_four_core_twisted_model(ast)
                self.assertEqual(core.canonical_model(ast), expected)
                self.assertTrue(audit["applied"])
                self.assertEqual(audit["normalized_structure"], "2×" + audit["section"])

    def test_four_core_quantity_rule_is_independent_decimal_operation(self):
        quantity, audit = apply_four_core_twisted_quantity(
            Decimal("12085.15"),
            {"applied":True,"family":"RYS","section":"1.5"},
        )
        self.assertEqual(quantity, Decimal("24170.30"))
        self.assertEqual(audit["rule_id"], "CABLE-TWISTED-4CORE-QUANTITY-002")
        self.assertEqual(audit["factor"], "2")

    def test_two_core_source_is_not_changed_or_multiplied(self):
        row = core.process_row({"row_id":"T2","model":"WDZBN-B1-RYS-2×1.5","quantity":"7.25","unit":"m"})
        self.assertEqual(row["model"], "WDZBN-RYS-B1-300/300V 2×1.5")
        self.assertFalse(row["model_rule_audit"]["applied"])
        self.assertEqual(row["quantity"], "7.25")
        self.assertEqual(row["quantity_rule_audit"]["factor"], "1")

    def test_independent_validator_rejects_nested_2x2_model(self):
        row = core.process_row({"row_id":"T3","model":"WDZBN-B1-RYS-4×1.5","quantity":"10","unit":"m"})
        groups = core.aggregate_rows([row])
        groups[0]["model"] = "WDZBN-RYS-B1-300/300V 2×2×1.5"
        findings = audit_four_core_twisted_pairs_independently([row], groups)
        self.assertIn("INDEPENDENT_TWISTED_MODEL_STRUCTURE_INVALID", {x["code"] for x in findings})

    def test_independent_validator_rejects_wrong_quantity_factor(self):
        row = core.process_row({"row_id":"T4","model":"WDZBN-B1-RYS-4×1.5","quantity":"10","unit":"m"})
        groups = core.aggregate_rows([row])
        row["quantity"] = "10"
        findings = audit_four_core_twisted_pairs_independently([row], groups)
        self.assertIn("INDEPENDENT_TWISTED_QUANTITY_MULTIPLIER_INVALID", {x["code"] for x in findings})


if __name__ == "__main__":
    unittest.main()
