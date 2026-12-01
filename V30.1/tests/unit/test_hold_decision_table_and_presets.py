import unittest

from v30core.mappings import resolve_project_mappings
from v30core.pipeline import run_pipeline


class TestHoldDecisionTableAndPresets(unittest.TestCase):
    def test_hold_decision_table_deduplicates_and_sums_quantities(self):
        rows = [
            {"row_id": "R01", "model": "RS485总线", "unit": "m", "quantity": "514.54"},
            {"row_id": "R04", "model": "WDZBN-B1-RY-2*1.5", "unit": "m", "quantity": "1312.42"},
            {"row_id": "R52", "model": "WDZBN-B1-RY-2X1.5", "unit": "m", "quantity": "65.18"},
            {"row_id": "R09", "model": "WDZBN-B1-RVS-2*1.5", "unit": "m", "quantity": "12935.08"},
            {"row_id": "R23", "model": "WDZBN-B1-RVS-2*1.5", "unit": "m", "quantity": "2994.8"},
            {"row_id": "R99", "model": "DZCN-YJY-0.6/1kV-3X4 SC25", "unit": "米", "quantity": "15"},
        ]
        result = run_pipeline({"batch_id": "TEST-HOLD-TABLE", "rows": rows})
        table = result["hold_decision_table"]
        self.assertEqual(table["hold_row_count"], 6)
        self.assertEqual(table["hold_group_count"], 4)

        by_key = {item["source_model"]: item for item in table["items"]}
        self.assertEqual(by_key["WDZBN-B1-RY-2*1.5"]["total_quantity"], "1377.6")
        self.assertEqual(by_key["WDZBN-B1-RY-2*1.5"]["row_ids"], ["R04", "R52"])
        self.assertEqual(by_key["WDZBN-B1-RVS-2*1.5"]["total_quantity"], "15929.88")
        self.assertEqual(by_key["WDZBN-B1-RVS-2*1.5"]["suggested_target"], "WDZBN-B1-RYS-2×1.5")
        self.assertEqual(by_key["DZCN-YJY-0.6/1kV-3X4 SC25"]["suggested_target"], "WDZCN-YJY-0.6/1kV-3×4")
        self.assertIsNone(by_key["RS485总线"]["suggested_target"])

    def test_preset_expansion_and_explicit_override(self):
        rows = [
            {"row_id": "R09", "model": "WDZBN-B1-RVS-2*1.5", "unit": "m", "quantity": "100"},
            {"row_id": "R10", "model": "WDZBN-B1-RVV-2*1.5", "unit": "m", "quantity": "50"},
        ]
        result = run_pipeline({
            "batch_id": "TEST-PRESET",
            "rows": rows,
            "mapping_presets": ["fire_alarm_wdz"],
            "project_mappings": [
                {
                    "source_model": "WDZBN-B1-RVV-2*1.5",
                    "target_model": "WDZBN-B1-RYY-2*1.5",
                    "scope": "current-batch",
                    "authorization_ref": "EXPLICIT-OVERRIDE-1",
                }
            ],
        })
        self.assertEqual(result["release_gate"]["status"], "RELEASED")
        self.assertEqual(result["hold_decision_table"]["hold_group_count"], 0)
        self.assertEqual(result["source_rows"][0]["mapping_audit"]["authorization_ref"], "PRESET-FIRE-ALARM-WDZ-V1")
        self.assertEqual(result["source_rows"][1]["mapping_audit"]["authorization_ref"], "EXPLICIT-OVERRIDE-1")

    def test_unknown_preset_raises(self):
        with self.assertRaises(ValueError):
            resolve_project_mappings(preset_names=["nonexistent_preset"])

    def test_wdz_yjv_to_yjy_pattern_preset(self):
        rows = [
            {"row_id": "R07", "model": "WDZ-YJV-5*4m㎡", "unit": "米", "quantity": "20"},
            {"row_id": "R08", "model": "WDZC-YJV-3*1.5m㎡", "unit": "米", "quantity": "10"},
            {"row_id": "R09", "model": "WDZA-YJV22-0.6/1kV 3*6", "unit": "米", "quantity": "30"},
        ]
        result = run_pipeline({
            "batch_id": "TEST-WDZ-YJV-AUTO",
            "rows": rows,
            "mapping_presets": ["wdz_yjv_to_yjy"],
        })
        self.assertEqual(result["release_gate"]["status"], "RELEASED")
        self.assertEqual(result["source_rows"][0]["model"], "WDZ-YJY-0.6/1kV 5×4")
        self.assertEqual(result["source_rows"][1]["model"], "WDZC-YJY-0.6/1kV 3×1.5")
        self.assertEqual(result["source_rows"][2]["model"], "WDZA-YJY23-0.6/1kV 3×6")
        self.assertIn("WDZ+YJV按规则更正为YJY", result["source_rows"][0]["remark"])
        self.assertIn("含外护套2→3", result["source_rows"][2]["remark"])


if __name__ == "__main__":
    unittest.main()
