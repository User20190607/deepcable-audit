import json
import unittest
from pathlib import Path

from v30core.validation.auxiliary_section_validator import (
    AUXILIARY_SECTION_TABLE, parse_unequal_core_model, validate_auxiliary_sections,
)


class AuxiliarySectionValidatorTests(unittest.TestCase):
    def test_full_user_confirmed_reference_table(self):
        cases = [
            ("3×2.5+1×1.5", "PASS"), ("3×4+2×2.5", "PASS"),
            ("3×6+2×4", "PASS"), ("3×10+2×6", "PASS"),
            ("3×16+2×10", "PASS"), ("3×25+2×16", "PASS"),
            ("3×35+2×16", "PASS"), ("3×50+2×25", "PASS"),\n            ("4×10+1×4", "HOLD"),
            ("3×70+2×35", "PASS"), ("3×95+2×50", "PASS"),
            ("3×120+2×70", "PASS"), ("3×150+2×70", "PASS"),
            ("3×185+2×95", "PASS"), ("3×240+2×120", "PASS"),
            ("3×300+2×150", "PASS"), ("3×400+2×185", "PASS"),
            ("4×50+1×25", "PASS"), ("3×35+1×16", "PASS"),
        ]
        for spec, expected in cases:
            with self.subTest(spec=spec):
                row = {"model": "ZC-YJV-0.6/1kV " + spec}
                if "+2×" in spec:
                    row["auxiliary_conductor_roles"] = ["N", "PE"]
                result = validate_auxiliary_sections([row])
                self.assertEqual(result["status"], expected, result)

    def test_three_plus_two_requires_explicit_n_and_pe_roles(self):
        row = {"model":"ZC-YJV-0.6/1kV 3×35+2×16","source_row_ids":["S1"]}
        result = validate_auxiliary_sections([row])
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("AUXILIARY_FUNCTION_UNCONFIRMED", {x["code"] for x in result["findings"]})
        row["auxiliary_conductor_roles"] = ["N", "PE"]
        result = validate_auxiliary_sections([row])
        self.assertEqual(result["status"], "PASS", result)

    def test_undersized_blocks_and_is_not_autocorrected(self):
        model = "ZC-YJV-0.6/1kV 3×240+2×100"
        result = validate_auxiliary_sections([{"model":model,"source_row_ids":["R1"]}],
                                             role_overrides=[{"target_model":model,"roles":["N","PE"],"authorization_ref":"USER-CONFIRMATION"}])
        self.assertEqual(result["status"], "HOLD")
        finding = result["findings"][0]
        self.assertEqual(finding["code"], "AUX_SECTION_BELOW_COMMON_REFERENCE")\n        self.assertEqual(finding["severity"], "HOLD")
        self.assertEqual(finding["required_auxiliary_section"], "120")
        self.assertEqual(finding["actual_auxiliary_section_each"], "100")
        self.assertEqual(finding["source_row_ids"], ["R1"])

    def test_oversized_warns_without_failing_or_rewriting(self):
        model = "ZC-YJV-0.6/1kV 3×150+2×95"
        result = validate_auxiliary_sections([{"model":model,"auxiliary_conductor_roles":["N","PE"]}])
        self.assertEqual(result["status"], "WARN")
        self.assertEqual(result["findings"][0]["code"], "AUX_SECTION_OVERSIZED")
        self.assertEqual(result["findings"][0]["required_auxiliary_section"], "70")
        self.assertEqual(result["findings"][0]["actual_auxiliary_section_each"], "95")
        self.assertEqual(result["checks"][0]["model"], model)

    def test_main_section_not_in_table_holds_without_interpolation(self):
        result = validate_auxiliary_sections([{"model":"ZC-YJV-0.6/1kV 3×500+2×240"}])
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["findings"][0]["code"], "AUX_SECTION_MAIN_SIZE_UNMAPPED")

    def test_actual_pen_does_not_borrow_n_pe_table(self):
        result = validate_auxiliary_sections([{
            "model":"ZC-YJV-0.6/1kV 3×35+1×16",
            "auxiliary_conductor_roles":["PEN"],
        }])
        self.assertEqual(result["status"], "HOLD")
        self.assertIn("PEN_CRITERIA_NOT_CONFIGURED", {x["code"] for x in result["findings"]})

    def test_unsupported_core_structure_holds(self):
        result = validate_auxiliary_sections([{"model":"ZC-YJV-0.6/1kV 3×35+3×16"}])
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["findings"][0]["code"], "AUX_STRUCTURE_UNSUPPORTED")

    def test_decimal_table_values(self):
        self.assertEqual(AUXILIARY_SECTION_TABLE[__import__("decimal").Decimal("150")],
                         __import__("decimal").Decimal("70"))


if __name__ == "__main__":
    unittest.main()
