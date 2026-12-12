import json
import unittest
from pathlib import Path

from tools.v31.pipeline import PipelineError, _product_index, run_pipeline

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "registries/v31"


def run(model):
    return run_pipeline(ROOT, [dict(row_id="1", raw_model=model, unit="m", quantity=6)])


class ProductMatrixTests(unittest.TestCase):
    def check(self, model, status):
        result = run(model)
        self.assertEqual(result["status"], "HOLD" if status == "HOLD" else "PASS", model)
        if status == "HOLD":
            self.assertIsNone(result["tsv"])
            return
        trace = next(t for t in result["rows"][0]["rule_trace"] if t["rule_id"] == "PRODUCT-MATRIX")
        self.assertEqual(trace["status"], status, model)
        self.assertEqual(bool(result["warnings"]), status == "REVIEW", model)
        self.assertEqual(str(result["rows"][0]["quantity"]), "6")

    def test_control_table_and_alias(self):
        for model in ["KVV 6×1", "KVVP2 4×10", "KVV22 7×1", "KVVP2/22 4×1.5",
                      "KVV32 19×0.75", "KVVR 61×0.5", "KVVRP 48×2.5"]:
            self.check(model, "MATCH")
        for model in ["KVV 20×4", "KVVP2 3×10", "KVV22 6×1", "ZC-KVVP2/22 4×1",
                      "KVV32 18×0.75", "KVVR 62×0.5", "KVVRP 49×2.5"]:
            self.check(model, "HOLD")
            self.assertIn("PRODUCT_MATRIX_REVIEW", run(model)["findings"][0]["message"])
        self.check("KVVP-22 7×1.5", "REVIEW")

    def test_rvvp_table_and_scoped_nominal_sizes(self):
        for spec in ["2×0.08", "3×4", "14×0.4", "16×2.5", "26×0.5"]:
            self.check("RVVP-300/300V " + spec, "MATCH")
        for model in ["RVVP 4×4", "RVVP 11×1", "RVVP 14×0.5", "RVVP 3×0.08",
                      "RVVP-300/500V 2×1", "RVVP 2×2×1", "BVR 1×0.4"]:
            self.check(model, "HOLD")

    def test_voltage_bands_and_core_counts(self):
        for volt, lo, below in [("3.6/6",10,6), ("6/6",16,10), ("6/10",16,10),
                                ("8.7/10",25,16), ("8.7/15",25,16), ("12/20",35,25),
                                ("18/20",50,35), ("18/30",50,35), ("21/35",50,35), ("26/35",50,35)]:
            self.check(f"YJV-{volt}kV 3×{lo}", "MATCH")
            self.check(f"YJV-{volt}kV 3×{below}", "REVIEW")
        self.check("YJV-8.7/15kV 4×120", "HOLD")
        self.check("YJV 4×120+1×70", "MATCH")
        self.check("YJV 4×10+1×4", "HOLD")
        self.check("YJV 1×800", "REVIEW")
        self.check("YJV 6×25", "HOLD")

    def test_bvr_supplier_range_is_advisory(self):
        self.check("BVR 1×0.75", "MATCH")
        self.check("BVR 1×1.0", "MATCH")
        self.check("BVR 1×1.5", "MATCH")
        self.check("BVR 1×2.5", "MATCH")
        self.check("BVR 1×70", "MATCH")
        self.check("BVR 1×120", "MATCH")
        self.check("BVR 1×185", "MATCH")
        self.check("BVR 1×200", "REVIEW")
        self.check("BVR 2×4", "HOLD")

    def test_missing_or_duplicate_binding(self):
        master = json.loads((REG / "product_identity_master_registry.v0.1.1.json").read_text(encoding="utf-8"))
        rules = json.loads((REG / "voltage_profile_registry.v1.json").read_text(encoding="utf-8"))["rules"]
        master["product_matrices"]["CTRL-1"]["models"].append("KVVP2")
        with self.assertRaisesRegex(PipelineError, "duplicate matrix"):
            _product_index(master, rules)
        master["product_matrices"]["CTRL-1"]["models"].pop()
        del master["product_matrices"]["CTRL-1"]
        with self.assertRaisesRegex(PipelineError, "incomplete voltage matrix"):
            _product_index(master, rules)
