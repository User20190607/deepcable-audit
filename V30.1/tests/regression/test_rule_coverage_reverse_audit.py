import unittest
from v30core.validation.rule_coverage import evaluate_rule_coverage
from v30core.validation.independent_validator import validate_prefixes_independently
from v30core.validation.reverse_audit import reverse_audit


class RYYPrefixRegressionTests(unittest.TestCase):
    def setUp(self):
        self.source = [
            {"row_id": "R1", "model": "RYY2×1.0", "quantity": "100"},
            {"row_id": "R2", "model": "RYS2×0.75", "quantity": "20"},
            {"row_id": "R3", "model": "RYSP2×1.0", "quantity": "30"},
            {"row_id": "R4", "model": "RYYP4×1.0", "quantity": "40"},
            {"row_id": "R5", "model": "RYYSP2×1.0", "quantity": "50"},
        ]

    def test_known_bad_output_with_missing_ryy_prefix_is_blocked(self):
        bad = [
            {"model": "RYY-300/500V 2×1.0", "source_row_ids": ["R1"], "quantity": "100"},
            {"model": "WDZ-RYS-300/300V 2×0.75", "source_row_ids": ["R2"], "quantity": "20"},
            {"model": "WDZ-RYSP-300/300V 1×2×1.0", "source_row_ids": ["R3"], "quantity": "30"},
            {"model": "WDZ-RYYP-300/300V 4×1.0", "source_row_ids": ["R4"], "quantity": "40"},
            {"model": "WDZ-RYYSP-300/300V 1×2×1.0", "source_row_ids": ["R5"], "quantity": "50"},
        ]
        coverage = evaluate_rule_coverage(self.source, bad)
        self.assertEqual(coverage["status"], "BLOCK")
        ryy = [x for x in coverage["checks"] if x["family"] == "RYY"][0]
        self.assertEqual(ryy["status"], "FAIL")
        self.assertTrue(validate_prefixes_independently(self.source, bad))
        self.assertEqual(reverse_audit(self.source, bad)["status"], "PASS")

    def test_corrected_output_passes_all_three_gates(self):
        good = [
            {"model": "WDZ-RYY-300/500V 2×1.0", "source_row_ids": ["R1"], "quantity": "100"},
            {"model": "WDZ-RYS-300/300V 2×0.75", "source_row_ids": ["R2"], "quantity": "20"},
            {"model": "WDZ-RYSP-300/300V 1×2×1.0", "source_row_ids": ["R3"], "quantity": "30"},
            {"model": "WDZ-RYYP-300/300V 4×1.0", "source_row_ids": ["R4"], "quantity": "40"},
            {"model": "WDZ-RYYSP-300/300V 1×2×1.0", "source_row_ids": ["R5"], "quantity": "50"},
        ]
        self.assertEqual(evaluate_rule_coverage(self.source, good)["status"], "PASS")
        self.assertEqual(validate_prefixes_independently(self.source, good), [])
        self.assertEqual(reverse_audit(self.source, good)["status"], "PASS")

    def test_yjy_prefix_rule_coverage_and_independent_audit(self):
        source = [
            {"row_id": "Y1", "model": "YJY-0.6/1kV 3×6+1×4"},
            {"row_id": "Y2", "model": "ZA-YJY-0.6/1kV 3×50"},
            {"row_id": "Y3", "model": "ZC-YJY-0.6/1kV 4×16"},
            {"row_id": "Y4", "model": "N-YJY-0.6/1kV 4×4"},
            {"row_id": "Y5", "model": "ZAN-YJY23-0.6/1kV 3×4"},
        ]
        good = [
            {"model": "WDZ-YJY-0.6/1kV 3×6+1×4", "source_row_ids": ["Y1"]},
            {"model": "WDZA-YJY-0.6/1kV 3×50", "source_row_ids": ["Y2"]},
            {"model": "WDZC-YJY-0.6/1kV 4×16", "source_row_ids": ["Y3"]},
            {"model": "WDZN-YJY-0.6/1kV 4×4", "source_row_ids": ["Y4"]},
            {"model": "WDZAN-YJY23-0.6/1kV 3×4", "source_row_ids": ["Y5"]},
        ]
        self.assertEqual(evaluate_rule_coverage(source, good)["status"], "PASS")
        self.assertEqual(validate_prefixes_independently(source, good), [])

        bad = [dict(row) for row in good]
        bad[1] = {"model": "ZA-YJY-0.6/1kV 3×50", "source_row_ids": ["Y2"]}
        self.assertEqual(evaluate_rule_coverage(source, bad)["status"], "BLOCK")
        self.assertTrue(validate_prefixes_independently(source, bad))

    def test_reverse_audit_blocks_missing_or_duplicated_source_lineage(self):
        bad = [{"model": "WDZ-RYY-300/500V 2×1.0",
                "source_row_ids": ["R1", "R1"], "quantity": "200"}]
        result = reverse_audit(self.source, bad)
        self.assertEqual(result["status"], "BLOCK")
        self.assertTrue(any(x["code"] == "SOURCE_ROW_NOT_MAPPED_EXACTLY_ONCE"
                            for x in result["findings"]))

    def test_pair_structure_is_independently_checked(self):
        from v30core.validation.independent_validator import validate_required_structure
        self.assertTrue(validate_required_structure("WDZ-RYSP-300/300V 2×1.0"))
        self.assertEqual(validate_required_structure("WDZ-RYSP-300/300V 1×2×1.0"), [])


if __name__ == "__main__":
    unittest.main()
