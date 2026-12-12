import json
import unittest
from pathlib import Path

from tools.v31.pipeline import PipelineError, _product_index, run_pipeline

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "registries/v31"


def run(model):
    return run_pipeline(ROOT, [dict(row_id="R", raw_model=model, unit="m", quantity="12")])


class MasterRoutingTests(unittest.TestCase):
    def setUp(self):
        self.master = json.loads((REGISTRY / "product_identity_master_registry.v0.1.0.json").read_text(encoding="utf-8"))
        self.voltage = json.loads((REGISTRY / "voltage_profile_registry.v1.json").read_text(encoding="utf-8"))["rules"]

    def test_every_identity_is_reachable(self):
        records = self.master["records"] + self.master["compatibility_records"]
        self.assertEqual(len(records), 86)
        for record in records:
            code = record["base_code"]
            with self.subTest(code=code):
                spec = "7×2.5" if record["category"] == "control_cable" else "1×2.5"
                if code in {"RVS", "N-RVS", "RYJS", "RYS", "RVSP"}:
                    spec = "2×1.5"
                if code == "RYJSP":
                    spec = "1×2×1.5"
                if code == "YJV22":
                    spec = "3×25"
                if record["runtime"]["voltage_family"] == "HV110":
                    spec = "64/110kV 1×630"
                if record["runtime"]["voltage_family"] == "COMPUTER":
                    spec = "300/500V 2×2×1.5"
                spec = {
                    "BYJS": "2×1.5", "PV1-F": "DC1500V 1×4", "RVV": "2×1.5",
                    "RYSP": "1×2×1.5", "RVVSP": "2×2×1.5", "RYYSP": "2×2×1.5",
                    "CAT6": "4×2×23AWG", "CAT5E": "4×2×24AWG",
                    "KYY": "4×1.5", "KYYP": "4×1.5",
                }.get(code, spec)
                result = run(f"{code} {spec}")
                if code in {"BY", "RY"}:
                    self.assertEqual(result["status"], "HOLD")
                    self.assertIn("PRODUCT_PREFIX_REQUIRED", result["findings"][0]["message"])
                    result = run(f"WDZ-{code}-450/750V 1×2.5")
                self.assertEqual(result["status"], "PASS", result["findings"])
                self.assertEqual(result["rows"][0]["product_id"], record["family_id"])
                traces = [t for t in result["rows"][0]["rule_trace"] if t["rule_id"] == "PRODUCT-MATRIX"]
                self.assertEqual(len(traces), 1)
                self.assertIn(traces[0]["status"], {"MATCH", "REVIEW"})
                self.assertTrue(traces[0]["source"])

    def test_unprofiled_screen_does_not_borrow_copper_tape_profile(self):
        result = run("KVVP-22 7×1.5")
        self.assertEqual(result["warnings"][0]["code"], "CONTROL_PROFILE_MISSING")
        self.assertEqual(result["rows"][0]["product_id"], "PF-KVVP-22")
        self.assertEqual(run("KVVP2-22 7×1.5")["warnings"], [])

    def test_control_table_boundaries(self):
        for spec, hold in [("48×1.5", False), ("49×1.5", True), ("61×1.0", False), ("4×6", True)]:
            result = run(f"KVVRP {spec}")
            self.assertEqual(result["status"], "HOLD" if hold else "PASS")
            if hold:
                self.assertIn("CTRL-7", result["findings"][0]["message"])

    def test_alias_and_voltage_share_the_matched_identity(self):
        result = run("ZC-KVVP2/22-450/750V-7×1.5")
        row = result["rows"][0]
        self.assertEqual(row["product_id"], "PF-KVVP2-22")
        self.assertEqual(row["voltage"], "450/750V")
        trace = next(t for t in row["rule_trace"] if t["rule_id"] == "PRODUCT-IDENTITY")
        self.assertEqual(trace["common_size_profile"], "CTBA-A2-G4")
        self.assertEqual(trace["material_check"], "PVC")
        self.assertEqual(run("WDZ-KVVP2/22 7×1.5")["status"], "HOLD")

    def test_conflicting_registry_entries_fail_closed(self):
        self.master["records"][0]["input_aliases"] = ["YJV"]
        with self.assertRaisesRegex(PipelineError, "ambiguous product spelling"):
            _product_index(self.master, self.voltage)
        self.master["records"][0]["runtime"]["voltage_family"] = "POWER"
        with self.assertRaisesRegex(PipelineError, "inconsistent product binding"):
            _product_index(self.master, self.voltage)
