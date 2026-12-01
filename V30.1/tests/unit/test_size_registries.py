import unittest
from v30core.validation.conductor_nominal_size_validator import validate_conductor_nominal_sizes
from v30core.validation.auxiliary_core_sizing_validator import validate_auxiliary_core_sizing
from v30core.validation.size_registry_independent_validator import (
    audit_nominal_sizes_independently, audit_auxiliary_pairings_independently,
)


class SeparateSizeRegistryTests(unittest.TestCase):
    def test_nominal_standard_size_is_reference_member(self):
        rows=[{"model":"ZC-YJV-0.6/1kV 3×240+2×120","source_row_ids":["A"]}]
        result=validate_conductor_nominal_sizes(rows)
        self.assertEqual(result["status"],"PASS",result)
        self.assertEqual(len(result["checks"]),2)
        self.assertEqual(audit_nominal_sizes_independently(rows),[])

    def test_100_is_not_in_provisional_nominal_size_set_and_holds(self):
        rows=[{"model":"ZC-YJV-0.6/1kV 3×240+2×100","source_row_ids":["B"]}]
        result=validate_conductor_nominal_sizes(rows)
        self.assertEqual(result["status"],"HOLD")
        self.assertIn("NOMINAL_SIZE_NOT_IN_PROVISIONAL_REGISTRY",{x["code"] for x in result["findings"]})
        self.assertEqual(audit_nominal_sizes_independently(rows)[0]["severity"],"HOLD")

    def test_common_auxiliary_pairing_is_reference_not_normative(self):
        rows=[{"model":"ZC-YJV-0.6/1kV 3×240+2×120","source_row_ids":["C"]}]
        result=validate_auxiliary_core_sizing(rows)
        self.assertEqual(result["findings"],[])
        self.assertEqual(result["checks"][0]["normative_status"],"NOT_A_NATIONAL_STANDARD_REQUIREMENT")
        self.assertEqual(audit_auxiliary_pairings_independently(rows),[])

    def test_deviation_from_common_pairing_warns_but_does_not_block(self):
        rows=[{"model":"ZC-YJV-0.6/1kV 3×240+2×150","source_row_ids":["D"]}]
        result=validate_auxiliary_core_sizing(rows)
        self.assertEqual(result["status"],"WARN")
        self.assertEqual(result["findings"][0]["severity"],"WARN")
        self.assertEqual(audit_auxiliary_pairings_independently(rows)[0]["severity"],"WARN")

    def test_below_common_auxiliary_pairing_holds_for_review(self):
        rows=[{"model":"ZC-YJV-0.6/1kV 4×10+1×4","source_row_ids":["IMG-ROW-3"]}]
        result=validate_auxiliary_core_sizing(rows)
        self.assertEqual(result["status"],"HOLD",result)
        self.assertEqual(result["findings"][0]["severity"],"HOLD")
        self.assertEqual(result["findings"][0]["actual_auxiliary_section_each_mm2"],"4")
        self.assertEqual(result["findings"][0]["reference_auxiliary_section_each_mm2"],"6")
        independent=audit_auxiliary_pairings_independently(rows)
        self.assertEqual(independent[0]["severity"],"HOLD")

    def test_unknown_main_size_holds_for_review_not_autocorrect(self):
        rows=[{"model":"ZC-YJV-0.6/1kV 3×500+2×240","source_row_ids":["E"]}]
        result=validate_auxiliary_core_sizing(rows)
        self.assertEqual(result["status"],"HOLD")
        self.assertEqual(result["findings"][0]["code"],"AUX_REFERENCE_MAIN_SIZE_UNMAPPED")


if __name__=="__main__":
    unittest.main()
