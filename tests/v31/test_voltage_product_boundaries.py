import unittest
from pathlib import Path

from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]


def run_model(model):
    row = {"row_id": "1", "raw_model": model, "quantity": "250", "unit": "米"}
    return run_pipeline(ROOT, [row])


class VoltageProductBoundaryTests(unittest.TestCase):
    def test_source_voltage_is_consumed_once(self):
        for voltage, spec, expected in [
            ("8.7/10kV", "3×240", "8.7/10kV"),
            ("8.7/15", "3×120", "8.7/15kV"),
            ("0.6/1", "4×25+1×16", "0.6/1kV"),
        ]:
            with self.subTest(voltage=voltage):
                result = run_model(f"ZC-YJV22-{voltage}-{spec}")
                self.assertEqual(result["status"], "PASS", result["findings"])
                self.assertEqual(result["tsv"].split("\t")[:3], [f"ZC-YJV22-{expected} {spec}", "m", "250"])

    def test_control_product_alias_uses_table_2_designation(self):
        for spec in ("4×4", "7×4", "4×2.5", "7×2.5", "10×2.5", "14×2.5", "7×1.5", "10×1.5", "14×1.5"):
            for product in ("KVVP2/22", "KVVP2-22"):
                with self.subTest(spec=spec, product=product):
                    raw = f"ZC-{product}-450/750V-{spec}"
                    result = run_model(raw)
                    self.assertEqual(result["status"], "PASS", result["findings"])
                    self.assertEqual(result["rows"][0]["raw_model"], raw)
                    self.assertEqual(result["tsv"].split("\t")[0], f"ZC-KVVP2-22-450/750V {spec}")

    def test_bvr_voltage_bands_and_trade_aliases(self):
        for section, expected in [
            ("0.75", "300/500V"),
            ("1.0", "300/500V"),
            ("1.5", "450/750V"),
            ("2.5", "450/750V"),
            ("185", "450/750V"),
        ]:
            result = run_model(f"BVR 1×{section}")
            self.assertEqual(result["status"], "PASS", result["findings"])
            self.assertEqual(result["rows"][0]["model"], f"BVR-{expected} 1×{section}")
        for model in ("BVR-450/750V 1×0.75", "BVR-300/500V 1×2.5"):
            result = run_model(model)
            self.assertEqual(result["status"], "HOLD", result["findings"])
            self.assertIsNone(result["tsv"])

    def test_conflicting_or_unsupported_voltage_holds(self):
        for model in (
            "ZC-YJV22-8.7/99-3×120",
            "ZC-YJV22-8.7/15-0.6/1kV-3×120",
            "ZC-KVVP2/22-8.7/10kV-4×4",
            "ZC-VV-8.7/15kV-3×120",
        ):
            with self.subTest(model=model):
                result = run_model(model)
                self.assertEqual(result["status"], "HOLD")
                self.assertIsNone(result["tsv"])
