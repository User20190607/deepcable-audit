import json
import unittest
from pathlib import Path


REGISTRY = (
    Path(__file__).resolve().parents[2]
    / "registries/v31/combustion_prefix_mapping_registry.v1.json"
)


class CPM007ZRYJVMappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        cls.rules = cls.registry["rules"]

    def test_global_zr_yjv_mapping_is_active(self):
        rule = next(rule for rule in self.rules if rule["rule_id"] == "CPM-007")
        self.assertEqual(rule["source_model_prefix"], "ZR-YJV")
        self.assertEqual(rule["canonical_model_prefix"], "ZC-YJV")
        self.assertEqual(rule["status"], "ACTIVE")
        self.assertEqual(rule["precedence"], "HIGHER_THAN_CPM-002")

    def test_mapping_is_exact_family_only(self):
        rule = next(rule for rule in self.rules if rule["rule_id"] == "CPM-007")
        self.assertTrue(any("Do not generalize" in item for item in rule["guardrails"]))
        self.assertIn("ZR-BV", " ".join(rule["guardrails"]))
        self.assertIn("ZR-BVR", " ".join(rule["guardrails"]))
        self.assertIn("ZR-BYJ", " ".join(rule["guardrails"]))

    def test_generic_zr_alias_defers_to_cpm007(self):
        generic = next(rule for rule in self.rules if rule["rule_id"] == "CPM-002")
        self.assertTrue(any("CPM-007" in item for item in generic["guardrails"]))
        self.assertIn(
            "apply_exact_authorized_product_family_mapping_by_highest_precedence",
            self.registry["execution_order"],
        )

    def test_existing_specific_mappings_are_preserved(self):
        expected = {
            "CPM-004": ("ZR-BYJ", "WDZ-BYJ"),
            "CPM-005": ("ZR-BV", "ZC-BV"),
            "CPM-006": ("ZR-BVR", "ZC-BVR"),
        }
        for rule_id, pair in expected.items():
            rule = next(rule for rule in self.rules if rule["rule_id"] == rule_id)
            self.assertEqual(
                (rule["source_model_prefix"], rule["canonical_model_prefix"]),
                pair,
            )


if __name__ == "__main__":
    unittest.main()
