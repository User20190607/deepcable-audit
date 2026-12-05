import json
import unittest
from pathlib import Path


REGISTRY = (
    Path(__file__).resolve().parents[2]
    / "registries/v31/combustion_prefix_mapping_registry.v1.json"
)


class CombustionPrefixMappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        cls.rules = cls.registry["rules"]

    def rule(self, rule_id):
        return next(rule for rule in self.rules if rule["rule_id"] == rule_id)

    def test_ungraded_zr_maps_to_zc(self):
        rule = self.rule("CPM-002")
        self.assertEqual((rule["source_prefix"], rule["canonical_prefix"]), ("ZR", "ZC"))
        self.assertEqual(rule["status"], "ACTIVE")
        self.assertIn("no explicit A/B/C grade", rule["scope"])

    def test_explicit_graded_prefixes_preserve_grade(self):
        expected = {
            "CPM-008": ("ZRA", "ZA"),
            "CPM-009": ("ZRB", "ZB"),
            "CPM-010": ("ZRC", "ZC"),
        }
        for rule_id, pair in expected.items():
            rule = self.rule(rule_id)
            self.assertEqual((rule["source_prefix"], rule["canonical_prefix"]), pair)
            self.assertEqual(rule["status"], "ACTIVE")

    def test_compound_and_product_family_rules_are_exact(self):
        expected = {
            "CPM-003": ("ZANH", "ZAN"),
            "CPM-004": ("ZR-BYJ", "WDZ-BYJ"),
            "CPM-005": ("ZR-BV", "ZC-BV"),
            "CPM-006": ("ZR-BVR", "ZC-BVR"),
            "CPM-007": ("ZR-YJV", "ZC-YJV"),
            "CPM-011": ("ZRN", "ZCN"),
        }
        for rule_id, pair in expected.items():
            rule = self.rule(rule_id)
            source = rule.get("source_prefix", rule.get("source_model_prefix"))
            target = rule.get("canonical_prefix", rule.get("canonical_model_prefix"))
            self.assertEqual((source, target), pair)

    def test_specific_rules_precede_generic_zr_rule(self):
        order = self.registry["execution_order"]
        self.assertLess(
            order.index("match_exact_compound_and_product_family_rules_first"),
            order.index("apply_exact_ungraded_ZR_to_ZC_rule_only_when_no_more_specific_rule_matches"),
        )

    def test_no_substring_replacement_or_grade_loss(self):
        zr = self.rule("CPM-002")
        joined = " ".join(zr["guardrails"])
        for token in ("ZRA", "ZRB", "ZRC", "ZRN", "ZRNH"):
            self.assertIn(token, joined)
        self.assertTrue(self.registry["normalization_policy"]["no_substring_replacement"])

    def test_legacy_conversion_is_not_certification_equivalence(self):
        note = self.registry["standard_reference"]["note"]
        self.assertIn("do not establish", note)
        self.assertIn("certification", note)


if __name__ == "__main__":
    unittest.main()
