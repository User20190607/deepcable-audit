import unittest
from decimal import Decimal
from pathlib import Path
from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]

class CompositeCableToSingleCoreTests(unittest.TestCase):
    def test_shorthand_311_and_roll_conversion(self):
        rows=[{"row_id":"Y1","raw_model":"YJV 3*95+50+25","quantity":"2","unit":"卷","remark":"楼层总电缆"}]
        result=run_pipeline(ROOT,rows,expand_row_ids=("Y1",),execution_id="V31-COMPOSITE-311-001")
        self.assertEqual(result["status"],"PASS",result.get("findings"))
        got={x["model"]:x["quantity"] for x in result["aggregate"]}
        self.assertEqual(got["YJV-0.6/1kV 1×95"],"600")
        self.assertEqual(got["YJV-0.6/1kV 1×50"],"200")
        self.assertEqual(got["YJV-0.6/1kV 1×25"],"200")
        self.assertEqual(sum(Decimal(x) for x in got.values()),Decimal("1000"))
        self.assertEqual(result["provenance"]["source_row_count"],1)
        self.assertEqual(result["audit"]["status"],"PASS")

    def test_explicit_311(self):
        rows=[{"row_id":"Y2","raw_model":"YJV-0.6/1kV 3×300+1×150+1×70","quantity":"75","unit":"m"}]
        result=run_pipeline(ROOT,rows,expand_row_ids=("Y2",))
        self.assertEqual(result["status"],"PASS",result.get("findings"))
        got={x["model"]:x["quantity"] for x in result["aggregate"]}
        self.assertEqual(got["YJV-0.6/1kV 1×300"],"225")
        self.assertEqual(got["YJV-0.6/1kV 1×150"],"75")
        self.assertEqual(got["YJV-0.6/1kV 1×70"],"75")

    def test_three_plus_two_is_preserved(self):
        rows=[{"row_id":"Y3","raw_model":"YJV 3×10+2×6","quantity":"12","unit":"m"}]
        result=run_pipeline(ROOT,rows)
        self.assertEqual(result["status"],"PASS",result.get("findings"))
        self.assertEqual(len(result["aggregate"]),1)
        self.assertEqual(result["aggregate"][0]["model"],"YJV-0.6/1kV 3×10+2×6")
        self.assertEqual(result["aggregate"][0]["quantity"],"12")

    def test_all_three_sections_are_nominal_checked(self):
        rows=[{"row_id":"Y4","raw_model":"YJV 3×95+50+1.3","quantity":"10","unit":"m"}]
        result=run_pipeline(ROOT,rows)
        self.assertEqual(result["status"],"HOLD")
        self.assertIsNone(result["tsv"])
        self.assertTrue(any("nominal section not registered" in str(x.get("message","")) for x in result["findings"]))

if __name__ == "__main__":
    unittest.main()
