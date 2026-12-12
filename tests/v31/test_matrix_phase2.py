"""End-to-end checks with independent expected values, including special units."""
import json
import unittest
from pathlib import Path

from tools.v31.pipeline import PipelineError, _product_index, run_pipeline

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "registries/v31"


def run(model, expand=False):
    return run_pipeline(ROOT, [dict(row_id="r", raw_model=model, unit="米", quantity="9.5")],
                        expand_row_ids=("r",) if expand else (), sort_rows=True)


class MatrixPhase2Tests(unittest.TestCase):
    def check(self, model, status="MATCH", expand=False):
        result = run(model, expand)
        if status == "HOLD":
            self.assertEqual(result["status"], "HOLD", model)
            self.assertIsNone(result["tsv"])
            return
        self.assertEqual(result["status"], "PASS", (model, result["findings"]))
        self.assertEqual(bool(result["warnings"]), status == "REVIEW", model)
        for row in result["rows"]:
            trace = next(t for t in row["rule_trace"] if t["rule_id"] == "PRODUCT-MATRIX")
            self.assertEqual(trace["status"], status, model)
            if not expand:
                self.assertEqual(str(row["quantity"]), "9.5")
        return result["rows"][0]

    def test_bvr_legacy_trade_alias_mapping(self):
        for spec, voltage, expected_supply in [
            ("0.75", "300/500V", "BV 300/500V 1×{section}(B)"),
            ("1.0", "300/500V", "BV 300/500V 1×{section}(B)"),
            ("1.5", "450/750V", "60227 IEC 01（BV）450/750V 1×1.5(B)"),
            ("2.5", "450/750V", "BVR铜芯聚氯乙烯绝缘软电缆"),
        ]:
            result = run("BVR " + "1×" + spec)
            self.assertEqual(result["status"], "PASS", result["findings"])
            row = result["rows"][0]
            self.assertEqual(row["model"], f"BVR-{voltage} 1×{spec}")
            trace = next(t for t in row["rule_trace"] if t["rule_id"] == "PRODUCT-MATRIX")
            self.assertEqual(trace["status"], "MATCH")
            self.assertIn(expected_supply, trace["band"]["supply_identity"])
        for wrong in ["BVR-450/750V 1×0.75", "BVR-300/500V 1×2.5"]:
            result = run(wrong)
            self.assertEqual(result["status"], "HOLD", (wrong, result["findings"]))
            self.assertIsNone(result["tsv"])

    def test_wires(self):
        for code in ("BV", "RV", "BYJ", "BYR", "RYJ"):
            self.assertEqual(self.check(code + " 1×1")["voltage"], "300/500V")
            self.assertEqual(self.check(code + " 1×1.5")["voltage"], "450/750V")
            self.check(code + " 2×2.5", "HOLD")
        self.check("BV 3×2.5", "HOLD")
        self.check("RVV-300/300V 2×0.5")
        self.check("RVV 4×0.75")
        self.check("RVV 1×2.5", "HOLD")
        self.check("RVV 8×0.75", "REVIEW")
        self.check("BLVV 1×1.5", "REVIEW")
        self.check("BVV 5×35")
        self.check("JHS 3×35")
        self.check("BYJS-300/300V 2×0.3", "REVIEW")
        self.check("BV 1×0.3", "HOLD")

    def test_expressions_and_authorization(self):
        for code in ("BYJ", "BYJR", "RYJS", "RYS", "RVS", "N-RVS"):
            model = code + (" 3×2.5" if code.startswith("BY") else " 4×1.5")
            self.check(model, "HOLD")
            self.check(model, expand=True)
        self.assertEqual(str(self.check("RYJS 7×1.5", expand=True)["quantity"]), "38.0")
        self.check("BBTRZ 4×70+1×35")
        self.check("BBTRZ 4×10+1×4", "HOLD")

    def test_groups_are_not_physical_cores(self):
        for code in ("DJYPVP", "DJYP2VP2", "DJYP3VP3", "DJYPVP22", "DJYJPV", "DJYPV", "DJYYP", "DJYVP"):
            self.check(code + "-300/500V 50×2×2.5")
            self.check(code + "-300/500V 24×3×0.5")
            self.check(code + "-300/500V 25×3×0.5", "HOLD")
            self.check(code + " 4×2×1", "HOLD")
        for code in ("RYJSP", "RYSP", "RVSP", "RYYSP", "RVVSP"):
            self.check(code + " 2×3×1", "HOLD")
        self.check("RVVSP 2×2×0.12")
        self.check("RYYSP 2×2×2.5")
        self.check("RYJSP 1×2×6")
        self.check("RYYP 14×0.4")
        self.check("RYJYP 14×1", "REVIEW")

    def test_non_power_gauges(self):
        for code, gauge in [("CAT6",23), ("CAT5E",24)]:
            model = f"{code} 4×2×{gauge}AWG"
            row = self.check(model)
            self.assertEqual(row["model"], model)
            self.assertIsNone(row["voltage"])
            self.assertEqual(row["section_unit"], "AWG")
            for bad in (code, model[:-3], model.replace("4×", "2×"), model.replace(" ", "-300/500V ")):
                self.check(bad, "HOLD")
        self.check("CAT6 4×2×24AWG", "REVIEW")

    def test_special_voltage_and_candidate_gates(self):
        for code in ("BY", "RY"):
            self.check("WDZ-" + code + " 1×4", "HOLD")
            self.check(code + "-450/750V 1×4", "HOLD")
            self.check("WDZ-" + code + "-450/750V 1×4", "REVIEW")
        self.check("PV1-F 1×4", "HOLD")
        self.check("PV1-F-DC1500V 1×4", "REVIEW")
        self.assertEqual(self.check("BTTZ 7×4")["voltage"], "750V")
        self.check("BTTZ-750V 19×1.5")
        self.check("BTTZ-0.6/1kV 1×95", "HOLD")
        self.assertEqual(self.check("RTTZ 5×6")["voltage"], "0.6/1kV")
        self.check("YJLW03-Z-64/110kV 1×630")
        self.check("YJLW03-64/110kV 1×25", "REVIEW")

    def test_matrix_coverage_and_invalid_units(self):
        master = json.loads((REG / "product_identity_master_registry.v0.1.1.json").read_text(encoding="utf8"))
        rules = json.loads((REG / "voltage_profile_registry.v1.json").read_text(encoding="utf8"))["rules"]
        matrices = master["product_matrices"]
        self.assertEqual(len({code for m in matrices.values() for code in m["models"]}), 86)
        del matrices["CAT6"]["unit"]
        with self.assertRaisesRegex(PipelineError, "unit mismatch"):
            _product_index(master, rules)
        matrices["CAT6"]["unit"] = "AWG"
        del matrices["RV"]["voltages"]["300/500V"]
        with self.assertRaisesRegex(PipelineError, "incomplete voltage matrix"):
            _product_index(master, rules)
