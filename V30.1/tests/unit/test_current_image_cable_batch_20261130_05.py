import unittest
from decimal import Decimal
from v30core.pipeline import run_pipeline


class CurrentImageCableBatch20261130_05Tests(unittest.TestCase):
    """Full V30.1 pipeline fixture for the five rows in the latest image."""

    def test_image_rows_voltage_units_and_quantities(self):
        payload = {
            "batch_id": "IMAGE-CABLE-20261130-05",
            "rows": [
                {"row_id":"IMG05-001","source_id":"user-image-20261130-05","model":"YJV4*120+1*70mm2","quantity":"151.5","unit":"米"},
                {"row_id":"IMG05-002","source_id":"user-image-20261130-05","model":"YJV-4*50+1*25mm2","quantity":"763","unit":"米","note":"分批进场"},
                {"row_id":"IMG05-003","source_id":"user-image-20261130-05","model":"YJV-5*16mm2","quantity":"100","unit":"米"},
                {"row_id":"IMG05-004","source_id":"user-image-20261130-05","model":"YJV-3*6mm2","quantity":"160","unit":"米"},
                {"row_id":"IMG05-005","source_id":"user-image-20261130-05","model":"BVR-2.5mm2","quantity":"60","unit":"米"},
            ],
        }
        result = run_pipeline(payload)

        self.assertEqual(result["release_gate"]["status"], "RELEASED",
                         result["validation"]["findings"])
        self.assertEqual(result["iterative_loop"]["release_status"], "RELEASED")
        self.assertGreaterEqual(result["iterative_loop"]["iteration_count"], 1)
        self.assertEqual(result["validation"]["rule_registry_alignment"]["status"], "PASS")
        self.assertEqual(result["validation"]["golden_dataset_audit"]["status"], "PASS")
        self.assertEqual(result["validation"]["reverse_audit"]["status"], "PASS")
        self.assertEqual(result["validation"]["quantity_evidence_findings"], [])
        self.assertEqual(result["validation"]["quantity_evidence_independent_findings"], [])
        self.assertEqual(len(result["aggregated_rows"]), 5)
        self.assertTrue(all(r["unit"] == "m" for r in result["aggregated_rows"]))
        self.assertEqual(
            {r["quantity"] for r in result["aggregated_rows"]},
            {"151.5","763","100","160","60"},
        )
        models = {r["model"] for r in result["aggregated_rows"]}
        self.assertTrue(any("0.6/1kV" in m and "120" in m for m in models), models)
        self.assertTrue(any("0.6/1kV" in m and "50" in m for m in models), models)
        self.assertTrue(any("0.6/1kV" in m and "5×16" in m for m in models), models)
        self.assertTrue(any("0.6/1kV" in m and "3×6" in m for m in models), models)
        self.assertTrue(any("450/750V" in m and "2.5" in m for m in models), models)
        total = sum((Decimal(r["quantity"]) for r in result["aggregated_rows"]), Decimal("0"))
        self.assertEqual(total, Decimal("1234.5"))


if __name__ == "__main__":
    unittest.main()
