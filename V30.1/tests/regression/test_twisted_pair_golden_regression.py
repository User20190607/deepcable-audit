import json
import unittest
from decimal import Decimal
from pathlib import Path

from v30core.compat import beta2_engine_snapshot as core
from v30core.validation.twisted_pair_independent_validator import audit_four_core_twisted_pairs_independently


class TwistedPairGoldenRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[2] / "datasets" / "golden" / "regression" / "twisted_pair_4core.json"
        cls.dataset = json.loads(path.read_text(encoding="utf-8"))

    def test_all_twisted_pair_golden_cases(self):
        for case in self.dataset["cases"]:
            with self.subTest(case_id=case["case_id"]):
                row = core.process_row({
                    "row_id":case["case_id"], "model":case["raw_model"],
                    "quantity":case["quantity"], "unit":case["unit"],
                })
                groups = core.aggregate_rows([row])
                self.assertEqual(row["model"], case["expected_model"])
                self.assertEqual(Decimal(row["quantity"]), Decimal(case["expected_quantity"]))
                self.assertEqual(row["model_rule_audit"]["applied"], case["expected_model_rule"])
                self.assertEqual(row["quantity_rule_audit"]["factor"], case["expected_quantity_factor"])
                self.assertEqual(audit_four_core_twisted_pairs_independently([row], groups), [])

    def test_no_case_contains_nested_double_pair_notation(self):
        for case in self.dataset["cases"]:
            self.assertNotIn("2×2×", case["expected_model"])


if __name__ == "__main__":
    unittest.main()
