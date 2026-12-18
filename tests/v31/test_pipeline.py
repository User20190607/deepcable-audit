import unittest
from pathlib import Path

from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]

class V31EndToEndPipelineTests(unittest.TestCase):
    def test_uploaded_three_row_fixture_completes_voltage_and_full_tsv(self):
        rows = [
            {"row_id": "R1", "raw_model": "RVV4×2.5mm²", "quantity": "3", "unit": "PCS", "remark": ""},
            {"row_id": "R2", "raw_model": "RVV4×0.75mm²", "quantity": "5", "unit": "PCS", "remark": ""},
            {"row_id": "R3", "raw_model": "BVR2.5mm²", "quantity": "3", "unit": "PCS", "remark": "黑色"},
        ]
        result = run_pipeline(ROOT, rows)
        self.assertEqual(result["status"], "PASS", result.get("findings"))
        self.assertIn("RVV-300/500V 4×2.5", result["tsv"])
        self.assertIn("RVV-300/500V 4×0.75", result["tsv"])
        self.assertIn("BVR-450/750V 1×2.5", result["tsv"])
        self.assertEqual(len(result["aggregate"]), 3)
        self.assertEqual(result["audit"]["status"], "PASS")
        tsv_lines = result["tsv"].splitlines()
        self.assertEqual(len(tsv_lines), len(result["aggregate"]))
        self.assertNotEqual(tsv_lines[0].split("\t")[0], "型号")
        self.assertTrue(all(len(line.split("\t")) == 5 for line in tsv_lines))
        self.assertTrue(all(line.split("\t")[3] == "" for line in tsv_lines))

    def test_ryjs_odd_core_count_rounds_up_and_quantity_uses_pair_count(self):
        from decimal import Decimal
        from tools.v31.twisted_pair_validator import apply_twisted_pair
        cases = [(2,2,1),(3,4,2),(4,4,2),(5,6,3),(6,6,3),
                 (7,8,4),(8,8,4),(10,10,5),(12,12,6),(14,14,7)]
        for requested, actual, factor in cases:
            row={"row_id":f"R{requested}","model":f"WDZCN-RYJS-B1-300/300V {requested}×1.5","quantity":"10","rule_trace":[]}
            out, findings=apply_twisted_pair(row)
            self.assertEqual(findings,[])
            self.assertIn(f"RYJS-B1-300/300V {actual}×1.5",out[0]["model"])
            self.assertEqual(out[0]["quantity"],Decimal(10*factor))
            self.assertEqual(out[0]["actual_core_count"],actual)
            self.assertEqual(out[0]["requested_core_count"],requested)

    def test_ryjsp_is_not_modified_by_ryjs_pair_rule(self):
        from tools.v31.twisted_pair_validator import apply_twisted_pair
        row={"row_id":"R1","model":"WDZCN-RYJSP-B1-300/300V 7×1.5","quantity":"10"}
        out, findings=apply_twisted_pair(row)
        self.assertEqual(findings,[])
        self.assertEqual(out[0]["model"],row["model"])
        self.assertEqual(out[0]["quantity"],row["quantity"])

    def test_missing_family_rule_holds_and_emits_no_tsv(self):
        rows = [{"row_id": "R1", "raw_model": "UNKNOWN 3×2.5", "quantity": "1", "unit": "m"}]
        result = run_pipeline(ROOT, rows)
        self.assertEqual(result["status"], "HOLD")
        self.assertIsNone(result["tsv"])

    def test_wrong_explicit_voltage_is_not_silently_replaced(self):
        rows = [{"row_id": "R1", "raw_model": "RVV-450/750V 4×2.5", "quantity": "1", "unit": "m"}]
        result = run_pipeline(ROOT, rows)
        self.assertEqual(result["status"], "HOLD")
        self.assertIsNone(result["tsv"])

    def test_quantity_conservation_after_aggregation(self):
        rows = [
            {"row_id": "R1", "raw_model": "RVV 4×2.5", "quantity": "1.25", "unit": "m"},
            {"row_id": "R2", "raw_model": "RVV 4×2.5", "quantity": "2.75", "unit": "米"},
        ]
        result = run_pipeline(ROOT, rows, aggregate_rows=True)
        self.assertEqual(result["status"], "PASS", result.get("findings"))
        self.assertEqual(result["aggregate"][0]["quantity"], "4.00")
        self.assertEqual(result["aggregate"][0]["source_row_ids"], ["R1", "R2"])

if __name__ == "__main__":
    unittest.main()
