import unittest
from v30core.pipeline import run_pipeline


class CurrentImageMaterialRowsPipelineTests(unittest.TestCase):
    """End-to-end V30.1 pipeline fixture transcribed from the user's material table."""

    def test_two_material_rows_normalize_and_release(self):
        payload = {
            "batch_id": "IMAGE-MATERIAL-20261130-01",
            "rows": [
                {
                    "row_id": "IMG-MAT-001",
                    "source_id": "user-image-material-table-20261130",
                    "model": "WDZB-YJY-B1-3*4",
                    "quantity": "8000",
                    "unit": "m",
                },
                {
                    "row_id": "IMG-MAT-002",
                    "source_id": "user-image-material-table-20261130",
                    "model": "WDZB-RYJY-B1-2*6",
                    "quantity": "4000",
                    "unit": "m",
                },
            ],
        }
        result = run_pipeline(payload)

        self.assertEqual(result["release_gate"]["status"], "RELEASED",
                         result["validation"]["findings"])
        self.assertEqual(result["iterative_loop"]["release_status"], "RELEASED")
        self.assertGreaterEqual(result["iterative_loop"]["iteration_count"], 1)
        self.assertEqual(result["validation"]["rule_registry_alignment"]["status"], "PASS")
        self.assertEqual(result["validation"]["golden_dataset_audit"]["status"], "PASS")
        self.assertEqual(result["validation"]["quantity_evidence_findings"], [])
        self.assertEqual(result["validation"]["quantity_evidence_independent_findings"], [])
        self.assertEqual(
            result["tsv5"].splitlines(),
            [
                "WDZB-YJY-B1-0.6/1kV 3×4\tm\t8000\t\t",
                "WDZB-RYJY-B1-300/500V 2×6\tm\t4000\t\t",
            ],
        )


if __name__ == "__main__":
    unittest.main()
