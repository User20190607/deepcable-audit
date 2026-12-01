import unittest
from v30core.validation.auxiliary_section_independent_validator import audit_auxiliary_sections_independently


class IndependentAuxiliarySectionAuditTests(unittest.TestCase):
    def test_independent_audit_accepts_user_confirmed_sizes(self):
        rows = [
            {"model":"ZC-YJV-0.6/1kV 3×120+2×70","source_row_ids":["A"],"auxiliary_conductor_roles":["N","PE"]},
            {"model":"ZC-YJV-0.6/1kV 3×35+2×16","source_row_ids":["B"],"auxiliary_conductor_roles":["PE","N"]},
            {"model":"ZC-YJV-0.6/1kV 4×50+1×25","source_row_ids":["C"]},
        ]
        self.assertEqual(audit_auxiliary_sections_independently(rows), [])

    def test_independent_audit_detects_undersized(self):
        rows = [{"model":"ZC-YJV-0.6/1kV 3×240+2×100","source_row_ids":["X"],"auxiliary_conductor_roles":["N","PE"]}]
        result = audit_auxiliary_sections_independently(rows)
        self.assertEqual(result[0]["code"], "INDEPENDENT_AUX_SECTION_BELOW_COMMON_REFERENCE")
        self.assertEqual(result[0]["severity"], "WARN")

    def test_independent_audit_detects_oversized(self):
        rows = [{"model":"ZC-YJV-0.6/1kV 3×150+2×95","source_row_ids":["X"],"auxiliary_conductor_roles":["N","PE"]}]
        result = audit_auxiliary_sections_independently(rows)
        self.assertEqual(result[0]["code"], "INDEPENDENT_AUX_SECTION_OVERSIZED")
        self.assertEqual(result[0]["severity"], "WARN")

    def test_independent_audit_holds_unknown_3_plus_2_roles(self):
        rows = [{"model":"ZC-YJV-0.6/1kV 3×35+2×16","source_row_ids":["X"]}]
        result = audit_auxiliary_sections_independently(rows)
        self.assertEqual(result[0]["code"], "INDEPENDENT_AUX_FUNCTION_UNCONFIRMED")
        self.assertEqual(result[0]["severity"], "HOLD")

    def test_independent_audit_does_not_apply_n_pe_table_to_pen(self):
        rows = [{"model":"ZC-YJV-0.6/1kV 3×35+1×16","auxiliary_conductor_roles":["PEN"]}]
        result = audit_auxiliary_sections_independently(rows)
        self.assertEqual(result[0]["code"], "INDEPENDENT_PEN_CRITERIA_NOT_CONFIGURED")
        self.assertEqual(result[0]["severity"], "HOLD")


if __name__ == "__main__":
    unittest.main()
