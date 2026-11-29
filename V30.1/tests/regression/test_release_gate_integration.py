import unittest
from v30core.pipeline import run_pipeline


class ReleaseGateIntegrationTests(unittest.TestCase):
    def test_missing_ryy_prefix_blocks_release_and_withholds_tsv(self):
        result = run_pipeline({
            "batch_id": "REG-PREFIX-001-BAD",
            "rows": [{"row_id": "RYY-1", "model": "RYY2×1.0",
                      "quantity": "100", "unit": "m"}],
        })
        self.assertEqual(result["release_gate"]["status"], "BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIsNotNone(result["draft_tsv5"])
        self.assertEqual(result["validation"]["rule_coverage"]["status"], "BLOCK")
        self.assertTrue(any(x["code"] == "INDEPENDENT_PREFIX_AUDIT_FAILED"
                            for x in result["validation"]["findings"]))

    def test_correct_wdz_ryy_prefix_still_holds_without_voltage_evidence(self):
        result = run_pipeline({
            "batch_id": "REG-PREFIX-001-GOOD",
            "rows": [{"row_id": "RYY-2", "model": "WDZ-RYY-300/500V 2×1.0",
                      "quantity": "100", "unit": "m"}],
        })
        self.assertEqual(result["release_gate"]["status"], "BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertEqual(result["validation"]["rule_coverage"]["status"], "PASS")
        self.assertEqual(result["validation"]["reverse_audit"]["status"], "PASS")
        self.assertTrue(any(x["code"] == "VOLTAGE_EVIDENCE_MISSING" for x in result["validation"]["findings"]))

    def test_duplicate_source_ids_are_rejected_before_release(self):
        result = run_pipeline({
            "batch_id": "REG-REVERSE-001",
            "rows": [
                {"row_id": "DUP", "model": "WDZ-RYY-300/500V 2×1.0",
                 "quantity": "50", "unit": "m"},
                {"row_id": "DUP", "model": "WDZ-RYY-300/500V 2×1.0",
                 "quantity": "50", "unit": "m"},
            ],
        })
        self.assertEqual(result["release_gate"]["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
