import json
import unittest
from pathlib import Path

POLICY_PATH = (
    Path(__file__).resolve().parents[2]
    / "registries/v31/aggregation_sorting_policy.v1.json"
)


class AggregationSortingPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
        cls.groups = cls.policy["primary_group_order"]

    def test_primary_groups_are_unique_and_ordered(self):
        ranks = [group["rank"] for group in self.groups]
        ids = [group["group_id"] for group in self.groups]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(len(ids), len(set(ids)))

    def test_user_confirmed_group_order(self):
        expected = [
            "HV_POWER", "MINERAL", "FIRE_LSZH_POWER",
            "FIRE_LSZH_SINGLE_WIRE", "FIRE_LSZH_CONTROL",
            "FIRE_LSZH_WEAK", "FIRE_WEAK_RESISTANT",
            "LSZH_POWER", "FLAME_POWER", "LSZH_SINGLE_WIRE",
            "LSZH_CONTROL", "LSZH_WEAK", "FLAME_WEAK",
            "CONTROL", "SINGLE_WIRE", "COMMUNICATION"
        ]
        self.assertEqual(
            [group["group_id"] for group in self.groups],
            expected
        )

    def test_mineral_structure_order(self):
        self.assertEqual(
            self.policy["structure_order"]["MINERAL"][:5],
            ["4×A+1×B", "3×A+2×B", "4×A", "3×A", "5×A"]
        )

    def test_original_order_override_disables_sort_and_aggregation(self):
        override = self.policy["original_order_override"].lower()
        self.assertIn("跳过", override)
        self.assertIn("排序", override)
        self.assertIn("聚合", override)

    def test_sorting_must_not_change_business_values(self):
        invariants = self.policy["invariants"]
        self.assertTrue(invariants["sort_does_not_change_model_or_quantity"])
        self.assertTrue(invariants["no_cross_family_merge"])
        self.assertTrue(invariants["preserve_b1_b2_and_fire_prefix_distinctions"])


if __name__ == "__main__":
    unittest.main()
