import json
import unittest
from pathlib import Path

from v30core.validation.auxiliary_section_validator import validate_auxiliary_sections
from v30core.validation.auxiliary_section_independent_validator import audit_auxiliary_sections_independently


class AuxiliarySectionGoldenRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset_path = Path(__file__).resolve().parents[2] / "datasets" / "golden" / "regression" / "auxiliary_section_pen_npe.json"
        cls.dataset = json.loads(cls.dataset_path.read_text(encoding="utf-8"))

    def test_every_golden_vector_matches_both_validators(self):
        for case in self.dataset["cases"]:
            with self.subTest(case_id=case["case_id"]):
                row = {"model":case["model"],"source_row_ids":[case["case_id"]]}
                if case["roles"] is not None:
                    row["auxiliary_conductor_roles"] = case["roles"]
                main = validate_auxiliary_sections([row])
                independent = audit_auxiliary_sections_independently([row])
                main_codes = {x["code"] for x in main["findings"]}
                independent_codes = {x["code"] for x in independent}
                self.assertEqual(main["status"], case["expected_status"], main)
                self.assertEqual(independent_codes, {
                    code for code in case["expected_codes"] if code.startswith("INDEPENDENT_")
                } | ({"INDEPENDENT_PEN_CRITERIA_NOT_CONFIGURED"} if "PEN_CRITERIA_NOT_CONFIGURED" in case["expected_codes"] else set()))
                for code in case["expected_codes"]:
                    if not code.startswith("INDEPENDENT_"):
                        self.assertIn(code, main_codes)

    def test_dataset_covers_required_outcomes(self):
        statuses = {case["expected_status"] for case in self.dataset["cases"]}
        self.assertTrue({"PASS","BLOCK","WARN","HOLD"}.issubset(statuses))
        self.assertTrue(any(case["case_id"].startswith("PEN-") for case in self.dataset["cases"]))


if __name__ == "__main__":
    unittest.main()
