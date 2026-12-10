import json
import unittest
from pathlib import Path

REGISTRY = (
    Path(__file__).resolve().parents[2]
    / "registries/v31/user_confirmed_correction_registry.v1.json"
)


class UserConfirmedCorrectionRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(REGISTRY.read_text(encoding="utf-8"))
        cls.rules = {rule["rule_id"]: rule for rule in cls.data["rules"]}
        cls.cases = cls.data["regression_cases"]

    def test_registry_is_active_and_exact_match_only(self):
        self.assertEqual(self.data["status"], "ACTIVE_USER_AUTHORIZED_RULESET")
        self.assertTrue(self.data["policy"]["exact_match_only"])
        self.assertTrue(self.data["policy"]["preserve_original_input"])

    def test_rys_and_ryjs_four_to_two_core_double_quantity(self):
        expected = {
            "UCR-001": ("WDZN-RYS 4×S", "WDZN-RYS 2×S", "2"),
            "UCR-002": ("WDZN-RYJS 4×S", "WDZN-RYJS 2×S", "2"),
            "UCR-003": ("WDZN-RYS-BVR 4×2.5", "WDZN-RYS 2×2.5", "2"),
        }
        for rule_id, values in expected.items():
            rule = self.rules[rule_id]
            self.assertEqual(
                (rule["source_pattern"] if "source_pattern" in rule else rule["source"],
                 rule["target_pattern"] if "target_pattern" in rule else rule["target"],
                 rule["quantity_multiplier"]),
                values,
            )

    def test_confirmed_wdz_product_family_mappings(self):
        self.assertEqual(self.rules["UCR-004"]["target_pattern"], "WDZ-RYJS-300/300V 2×S")
        self.assertEqual(self.rules["UCR-005"]["target"], "WDZ-RYJY")
        self.assertEqual(self.rules["UCR-006"]["target"], "WDZN-RYJY")
        self.assertEqual(self.rules["UCR-008"]["target"], "WDZN-RYJYP 2×1.5")

    def test_rvsp_pair_notation_does_not_change_quantity(self):
        for rule_id in ("UCR-009", "UCR-010", "UCR-011"):
            self.assertEqual(self.rules[rule_id]["quantity_multiplier"], "1")

    def test_auxiliary_core_corrections_preserve_quantity_and_original_remark(self):
        for rule_id, original in (
            ("UCR-014", "原4×150+1×95"),
            ("UCR-015", "原4×150+1×90"),
            ("UCR-016", "原3×150+2×95"),
        ):
            rule = self.rules[rule_id]
            self.assertEqual(rule["remark_template"], original)
            self.assertEqual(rule["quantity_multiplier"], "1")

    def test_regression_examples_are_present(self):
        self.assertGreaterEqual(len(self.cases), 18)
        inputs = {case["input"] for case in self.cases}
        self.assertIn("WDZN-RYS 4×1.5", inputs)
        self.assertIn("WDZ-RV 2×0.5", inputs)
        self.assertIn("WDZAN-YJY22-8.7/15kV 3×300", inputs)
        self.assertIn("BTTRZ-1.0 3×35+2×16", inputs)

    def test_exact_prefix_scope_does_not_expand_to_all_wdz_prefixes(self):
        for rule_id in ("UCR-005", "UCR-006"):
            rule = self.rules[rule_id]
            self.assertIn("exact", rule["constraints"][0].lower())


if __name__ == "__main__":
    unittest.main()
