import unittest
from pathlib import Path
from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]


def row(i, model, quantity=20, remark=""):
    return dict(row_id=str(i), raw_model=model, quantity=str(quantity), unit="m", remark=remark)


class ReleaseTests(unittest.TestCase):
    def test_review_reasons(self):
        for model, reason in [
            ("YJV 4×10+1×4", "AUXILIARY_REFERENCE_REVIEW"),
            ("YJV 4×10+1×95", "AUXILIARY_REFERENCE_REVIEW"),
            ("YJV 0×25", "INVALID_CORE_STRUCTURE"),
            ("YJV 1.5×25", "INVALID_CORE_STRUCTURE"),
            ("WDZ-YJV 3×25+2×16", "LOW_SMOKE_PVC_CONFLICT"),
            ("WDZN-KVV 4×4", "LOW_SMOKE_PVC_CONFLICT"),
            ("YJV22 1×185", "SINGLE_CORE_ARMOUR_REVIEW"),
            ("YJV 3×95+1×50+1×25", "EXPANSION_AUTHORIZATION_REQUIRED"),
            ("BYJ 3×2.5", "EXPANSION_AUTHORIZATION_REQUIRED"),
            ("RYJS 4×1.5", "EXPANSION_AUTHORIZATION_REQUIRED"),
        ]:
            with self.subTest(model=model):
                result = run_pipeline(ROOT, [row(1, model)])
                self.assertIsNone(result["tsv"])
                self.assertIn(reason, str(result["findings"]))

    def test_scope_and_quantity(self):
        rows = [row(i, "YJV 3×95+1×50+1×25") for i in (1, 2)]
        limited = run_pipeline(ROOT, rows, expand_row_ids=("1",))
        self.assertEqual([f["row_id"] for f in limited["findings"]], ["2"])
        result = run_pipeline(ROOT, rows[:1], expand_row_ids=("1",))
        self.assertEqual([r["quantity"] for r in result["aggregate"]], ["60", "20", "20"])
        self.assertEqual(result["aggregate"][0]["remark"], "3×20")

    def test_default_order_and_opt_in_views(self):
        rows = [row(i, f"YJV 3×{size}", n)
                for i, (size, n) in enumerate([(25, 35), (25, 114), (120, 2), (95, 6)])]
        self.assertEqual([r["quantity"] for r in run_pipeline(ROOT, rows)["aggregate"]],
                         ["35", "114", "2", "6"])
        view = run_pipeline(ROOT, rows, aggregate_rows=True, sort_rows=True)
        self.assertEqual(view["tsv"].splitlines(), [
            "YJV-0.6/1kV 3×120\tm\t2\t\t",
            "YJV-0.6/1kV 3×95\tm\t6\t\t",
            "YJV-0.6/1kV 3×25\tm\t149\t\t114+35",
        ])

    def test_colours_retain_unique_sources(self):
        rows = [row(1, "BVR 1×4", 30, "黑"), row(2, "BVR 1×4", 20, "红")]
        view = run_pipeline(ROOT, rows, aggregate_rows=True)
        self.assertEqual(view["aggregate"][0]["source_row_ids"], ["1", "2"])
        self.assertEqual(view["aggregate"][0]["remark"], "红20黑30")

    def test_grade_boundary_and_valid_pair(self):
        view = run_pipeline(ROOT, [row(1, "WDZA-YJY-B1 5×6"), row(2, "YJV 4×10+1×6")])
        self.assertEqual(view["status"], "PASS", view["findings"])
        self.assertIn("WDZA-YJY-B1-0.6/1kV 5×6", view["tsv"])
