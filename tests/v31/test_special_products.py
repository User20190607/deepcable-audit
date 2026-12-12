import unittest
from pathlib import Path

from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]


def process(*models):
    rows = [dict(row_id=str(i), raw_model=model, quantity="1", unit="m")
            for i, model in enumerate(models)]
    return run_pipeline(ROOT, rows)


class SpecialProducts(unittest.TestCase):
    def test_customer_prefix_and_all_eighteen_sizes(self):
        sizes = ["3×" + pair for pair in
                 "50+2×25 70+2×35 95+2×50 120+2×70 150+2×70 185+2×95 240+2×120".split()]
        sizes += ["4×" + pair for pair in
                  "10+1×6 16+1×10 25+1×16 35+1×16 50+1×25 70+1×35 95+1×50 120+1×70 150+1×70 185+1×95 240+1×120".split()]
        models = ["WDZB1N-YJY-0.6/1kV " + size for size in sizes]
        result = process(*models)
        self.assertEqual(result["status"], "PASS", result["findings"])
        self.assertEqual([r["model"] for r in result["rows"]], models)

    def test_noninterchangeable_prefixes(self):
        models = [p + "-YJY-0.6/1kV 3×25+2×16" for p in ("WDZB1N", "WDZBN", "WDZN", "ZBN", "ZCN")]
        self.assertEqual([r["model"] for r in process(*models)["rows"]], models)
        self.assertEqual(process("WDZB1N-YJY-B2 5×6")["status"], "HOLD")

    def test_source_cases(self):
        for raw, expected in [
            ("ZC-YJLW03-64/110-1×630", "ZC-YJLW03-64/110kV 1×630"),
            ("ZC-YJLW03-Z 64/110-1×630", "ZC-YJLW03-Z-64/110kV 1×630"),
            ("RTTZ-5×6", "RTTZ-0.6/1kV 5×6"),
            ("WDZC-BYJ-B1-2.5", "WDZC-BYJ-B1-450/750V 1×2.5"),
            ("ZBN-YJV22 2×4", "ZBN-YJV22-0.6/1kV 2×4"),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(process(raw)["tsv"], expected + "\tm\t1\t\t")

    def test_hold_boundaries(self):
        for raw in ("ZBN-YJV22 1×185", "YJLW03 1×630", "YJLW03-0.6/1kV 1×630",
                    "YJLW03-64/110kV 3×630", "RTTZ-8.7/15kV 5×6", "DJYPVP 4×2×1.5",
                    "DJYPVP-300/500V 4×1.5", "DJYPVP-300/500V 4×2×1.3"):
            with self.subTest(raw=raw):
                result = process(raw)
                self.assertEqual(result["status"], "HOLD")
                self.assertIsNone(result["tsv"])

    def test_distinct_shields_and_groups(self):
        codes = ("DJYPV", "DJYVP", "DJYPVP", "DJYP2VP2", "DJYP3VP3", "DJYPVP22")
        models = [code + "-300/500V 4×2×1.5" for code in codes]
        models.append("DJYP3VP3-300/500V 4×3×1.5")
        result = process(*models)
        self.assertEqual(result["status"], "PASS", result["findings"])
        self.assertEqual([row["model"] for row in result["rows"]], models)
