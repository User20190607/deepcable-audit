import unittest
from decimal import Decimal
from pathlib import Path

from tools.v31.independent_quality_audit import audit_source_fields
from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]


class SourceFieldLoopTests(unittest.TestCase):
    def test_raw_inputs_enter_through_normal_pipeline(self):
        cases = [
            ("ZC-YJV22-8.7/15-3×120", "ZC-YJV22-8.7/15kV 3×120", ""),
            ("ZC-KVVP2/22-450/750V-4×4", "ZC-KVVP2-22-450/750V 4×4", ""),
            ("NH-BV-750-2.5", "N-BV-450/750V 1×2.5", ""),
            ("NH-RVSP-2×2.5", "N-RVSP-300/300V 1×2×2.5", ""),
            ("BVR-1*50黄绿双色接地软铜线", "BVR-450/750V 1×50", "黄绿双色接地软铜线"),
        ]
        rows = [dict(row_id=str(i), raw_model=raw, unit="米", quantity="6")
                for i, (raw, _, _) in enumerate(cases)]
        result = run_pipeline(ROOT, rows)
        self.assertEqual(result["status"], "PASS", result["findings"])
        self.assertEqual([(r["raw_model"], r["model"], r["remark"]) for r in result["rows"]], cases)

    def test_independent_audit_detects_each_field_even_when_totals_match(self):
        source = dict(raw_model="ZC-YJV22-8.7/15-3×120", unit="米", quantity="6", remark="一段")
        good = dict(row_id="1", model="ZC-YJV22-8.7/15kV 3×120", voltage="8.7/15kV",
                    quantity=Decimal(6), unit="m", remark="一段")
        for changes in [
            dict(voltage="0.6/1kV", model="ZC-YJV22-0.6/1kV 3×120"),
            dict(model="ZC-YJV-8.7/15kV 3×120"), dict(model="ZC-YJV22-8.7/15kV 3×125"),
            dict(model="ZC-YJV22-8.7/15kV 2×120"), dict(unit="卷"), dict(quantity=5), dict(remark=""),
        ]:
            with self.subTest(changes=changes):
                self.assertTrue(audit_source_fields(source, dict(good, **changes), [], {}))
