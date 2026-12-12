"""Full V31 regression for coloured ZC-BVR rolls and ZC-RVV."""
import unittest
from decimal import Decimal
from pathlib import Path

from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]


class ZCBVRBatchExecutionTests(unittest.TestCase):
    def test_roll_conversion_voltage_sections_and_colour_aggregation(self):
        specs = [
            ("6", "黄色", 2), ("6", "绿色", 2), ("6", "红色", 2), ("6", "蓝色", 4),
            ("4", "黄色", 22), ("4", "绿色", 22), ("4", "红色", 22), ("4", "蓝色", 40), ("4", "双色", 8),
            ("2.5", "黄色", 25), ("2.5", "绿色", 25), ("2.5", "红色", 25), ("2.5", "蓝色", 60), ("2.5", "双色", 40),
            ("1.5", "黄色", 10), ("1.5", "绿色", 10), ("1.5", "红色", 10), ("1.5", "蓝色", 25), ("1.5", "双色", 60),
        ]
        rows = [
            {
                "row_id": f"B{i + 1:02d}",
                "raw_model": f"ZC-BVR {section}平方",
                "quantity": str(rolls),
                "unit": "卷",
                "remark": colour,
            }
            for i, (section, colour, rolls) in enumerate(specs)
        ]
        rows.append({
            "row_id": "R20",
            "raw_model": "ZC-RVV 2×1.0",
            "quantity": "2",
            "unit": "卷",
            "remark": "白色",
        })

        result = run_pipeline(ROOT, rows, aggregate_rows=True, execution_id="V31-ZCBVR-20261210")

        self.assertEqual(result["status"], "PASS", result.get("findings"))
        got = {x["model"]: (x["quantity"], x["remark"]) for x in result["aggregate"]}
        self.assertEqual(got["ZC-BVR-450/750V 1×6"], ("1000", "黄200绿200红200蓝400"))
        self.assertEqual(got["ZC-BVR-450/750V 1×4"], ("11400", "黄2200绿2200红2200蓝4000双800"))
        self.assertEqual(got["ZC-BVR-450/750V 1×2.5"], ("17500", "黄2500绿2500红2500蓝6000双4000"))
        self.assertEqual(got["ZC-BVR-450/750V 1×1.5"], ("11500", "黄1000绿1000红1000蓝2500双6000"))
        self.assertEqual(got["ZC-RVV-300/500V 2×1.0"], ("200", "白200"))
        self.assertEqual(
            sum(Decimal(x["quantity"]) for x in result["aggregate"]),
            Decimal("41600"),
        )
        self.assertEqual(result["audit"]["status"], "PASS")
        self.assertEqual(result["provenance"]["source_row_count"], 20)

        tsv_lines = result["tsv"].splitlines()
        self.assertEqual(len(tsv_lines), len(result["aggregate"]))
        self.assertNotEqual(tsv_lines[0].split("\t")[0], "型号")
        self.assertTrue(all(len(line.split("\t")) == 5 for line in tsv_lines))
        self.assertTrue(all(line.split("\t")[3] == "" for line in tsv_lines))


if __name__ == "__main__":
    unittest.main()
