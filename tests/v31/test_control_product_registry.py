import json
import unittest
from pathlib import Path

from tools.v31.independent_quality_audit import audit_control_identities
from tools.v31.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[2]
MASTER = ROOT / "registries/v31/product_identity_master_registry.v0.1.0.json"

# Independent inventory from the source Appendix A.1, including its three
# draft-source additions. These expected values must not come from the parser.
APPENDIX_A1 = """
KVV KVVP KVVP2 KVVP3 KVVP4 KVV22 KVVP-22 KVVP2-22 KVV32 KVVR KVVRP
KYJV KYJVP KYJVP2 KYJVP3 KYJVP4 KYJV22 KYJVP2-22 KYJV32
KYJY KYJYP KYJYP2 KYJYP3 KYJYP4 KYJY23 KYJYP2-23 KYJY33 KFF KFFP
""".split()


def row(row_id, model):
    return {"row_id": str(row_id), "raw_model": model, "quantity": "1", "unit": "米"}


class ControlProductRegistryTests(unittest.TestCase):
    def test_every_appendix_identity_round_trips_in_one_batch(self):
        master = json.loads(MASTER.read_text(encoding="utf-8"))
        codes = [r["base_code"] for r in master["records"] if r["category"] == "control_cable"]
        self.assertCountEqual(codes, APPENDIX_A1)
        rows = [row(i, f"{code}-450/750V-7×1.5") for i, code in enumerate(APPENDIX_A1)]
        result = run_pipeline(ROOT, rows)
        self.assertEqual(result["status"], "PASS", result["findings"])
        self.assertCountEqual(result["tsv"].splitlines(),
                              [f"{code}-450/750V 7×1.5\tm\t1\t\t" for code in APPENDIX_A1])

    def test_alias_aggregates_only_with_same_screen_and_armour(self):
        codes = ["KVVP2/22", "KVVP2-22", "KVVP-22", "KVVP2"]
        rows = [row(i, f"ZC-{code}-450/750V-4×4") for i, code in enumerate(codes)]
        result = run_pipeline(ROOT, rows, aggregate_rows=True)
        self.assertEqual(result["status"], "PASS", result["findings"])
        self.assertEqual([r["raw_model"] for r in result["rows"]], [r["raw_model"] for r in rows])
        quantities = {r["model"]: r["quantity"] for r in result["aggregate"]}
        self.assertEqual(quantities, {"ZC-KVVP2-22-450/750V 4×4": "2",
                                      "ZC-KVVP-22-450/750V 4×4": "1",
                                      "ZC-KVVP2-450/750V 4×4": "1"})

    def test_unregistered_suffixes_hold(self):
        for code in ("KVVP2/23", "KYJYP2/23", "KVVP2-99"):
            with self.subTest(code=code):
                result = run_pipeline(ROOT, [row(1, f"{code}-450/750V-4×4")])
                self.assertEqual(result["status"], "HOLD")
                self.assertIsNone(result["tsv"])

    def test_core_count_is_not_consumed_as_a_product_suffix(self):
        result = run_pipeline(ROOT, [row(1, "KVVP 24×1.5")])
        self.assertEqual(result["status"], "PASS", result["findings"])
        self.assertEqual(result["rows"][0]["model"], "KVVP-450/750V 24×1.5")

    def test_independent_audit_rejects_changed_screen_construction(self):
        master = json.loads(MASTER.read_text(encoding="utf-8"))
        original = row(1, "ZC-KVVP2/22-450/750V-4×4")
        incorrect = dict(original, family="CONTROL", voltage="450/750V",
                         model="ZC-KVVP-22-450/750V 4×4")
        findings = audit_control_identities([incorrect], master)
        self.assertEqual([f["code"] for f in findings], ["INDEPENDENT_CONTROL_IDENTITY_MISMATCH"])
