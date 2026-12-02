"""Regression checks for the GB/T 19666-2019 characteristic registry."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / "v30core" / "rules" / "gbt19666_characteristic_registry.json"

class TestGBT19666Registry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

    def test_table2_exact_whitelist(self):
        codes = {x["code"] for x in self.registry["table2_flame_retardant"]}
        expected = {
            "ZA", "ZB", "ZC", "ZD",
            "WDZ", "WDZA", "WDZB", "WDZC", "WDZD",
            "WDUZ", "WDUZA", "WDUZB", "WDUZC", "WDUZD",
        }
        self.assertEqual(codes, expected)

    def test_table3_exact_canonical_combinations_excluding_source_anomalies(self):
        codes = {
            variant["code"]
            for row in self.registry["table3_fire_resistant"]
            for variant in row["variants"]
        }
        expected = {
            "N", "NJ", "NS",
            "ZAN", "ZANJ", "ZANS", "ZBN", "ZBNJ", "ZBNS",
            "ZCN", "ZCNJ", "ZCNS", "ZDN", "ZDNJ", "ZDNS",
            "WDZN", "WDZNJ", "WDZNS",
            "WDZAN", "WDZANJ", "WDZANS",
            "WDZBN", "WDZBNJ", "WDZBNS",
            "WDZCN", "WDZCNJ", "WDZCNS",
            "WDZDN", "WDZDNJ", "WDZDNS",
            "WDUZN", "WDUZNJ", "WDUZNS",
            "WDUZAN", "WDUZANJ", "WDUZANS",
            "WDUZBN", "WDUZBNJ", "WDUZBNS",
            "WDUZCN", "WDUZCNJ", "WDUZCNS",
            "WDUZDN", "WDUZDNJ", "WDUZDNS",
        }
        self.assertEqual(codes, expected)

    def test_source_anomalies_are_not_silently_canonicalized(self):
        anomalies = {x["printed_source_code"]: x for x in self.registry["source_anomalies"]}
        self.assertEqual(anomalies["WDBZNS"]["expected_by_5_1_2_order"], "WDZBNS")
        self.assertEqual(anomalies["WDUBZNS"]["expected_by_5_1_2_order"], "WDUZBNS")
        for anomaly in anomalies.values():
            self.assertEqual(anomaly["status"], "SOURCE_TEXT_ANOMALY_PENDING_OFFICIAL_ERRATUM")
            self.assertIn("do not silently rewrite", anomaly["policy"])

    def test_order_and_scope_guards(self):
        self.assertEqual(
            self.registry["ordering_rule"],
            ["无卤（含卤省略）", "低烟", "低毒", "阻燃", "耐火"],
        )
        self.assertIn("GB31247_B1_B2", self.registry["exclusions_and_boundaries"])
        self.assertIn("mapping authorization", self.registry["exclusions_and_boundaries"]["WDZ_prefix_mapping"])

if __name__ == "__main__":
    unittest.main()
