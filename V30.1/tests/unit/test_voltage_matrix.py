import unittest
from decimal import Decimal
from v30core.compat.beta2_engine_snapshot import parse_model, validate_ast
from v30core.validation.voltage_matrix import (
    validate_voltage_matrix, identify_voltage_family, _section
)

class VoltageMatrixTests(unittest.TestCase):
    def check(self, model, expected_status="PASS", source_rows=None, overrides=None):
        result = validate_voltage_matrix(
            [{"model": model, "source_row_ids": [x["row_id"] for x in (source_rows or [])]}],
            source_rows=source_rows, project_overrides=overrides,
        )
        self.assertEqual(result["status"], expected_status, result)
        return result

    def test_prompt_locked_families(self):
        cases = [
            ("WDZ-RVV-300/500V 2×1.5", "RVV"),
            ("WDZ-RYJY-300/500V 2×1.5", "RYJY"),
            ("WDZ-RYY-300/500V 2×1.5", "RYY"),
            ("WDZ-JHS-300/500V 2×1.5", "JHS"),
            ("WDZ-RVVP-300/300V 2×1.0", "RVVP"),
            ("WDZ-RYJYP-300/300V 2×1.0", "RYJYP"),
            ("WDZ-RYJSP-300/300V 1×2×1.0", "RYJSP"),
            ("WDZ-RYJS-300/300V 2×1.0", "RYJS"),
            ("WDZ-BVR-450/750V 1×2.5", "BVR"),
            ("WDZ-BYJR-450/750V 1×2.5", "BYJR"),
            ("WDZ-BVV-300/500V 2×1.5", "BVV"),
            ("WDZ-KVVRP-450/750V 4×1.5", "CONTROL"),
            ("WDZ-DJYPV-300/500V 2×1.0", "COMPUTER"),
            ("PV1-F DC1500V 1×4", "PV1-F"),
            ("ZC-YJV-0.6/1kV 4×25+1×16", "POWER"),
            ("BTTZ-0.6/1kV 4×25", "MINERAL"),
        ]
        for model, family in cases:
            with self.subTest(model=model):
                self.assertEqual(identify_voltage_family(model), family)
                self.check(model)

    def test_byj_threshold_boundaries(self):
        self.check("WDZ-BYJ-300/500V 1×1.0")
        self.check("WDZ-BYJ-450/750V 1×1.5")
        self.assertEqual(self.check("WDZ-BYJ-300/500V 1×1.5", "BLOCK")["findings"][0]["code"],
                         "VOLTAGE_MISMATCH")
        self.assertEqual(self.check("WDZ-BYJ-300/500V 1×1.25", "HOLD")["findings"][0]["code"],
                         "VOLTAGE_THRESHOLD_GAP")

    def test_rv_uses_strict_1_5_boundary(self):
        self.check("WDZ-RV-300/500V 1×1.0")
        self.check("WDZ-RV-450/750V 1×1.5")
        self.assertEqual(self.check("WDZ-RV-300/500V 1×1.5", "BLOCK")["findings"][0]["code"],
                         "VOLTAGE_MISMATCH")

    def test_rv_strict_threshold_includes_1_25(self):
        self.check("WDZ-RV-300/500V 1×1.25")

    def test_byr_and_byjs_follow_m4_threshold(self):
        self.check("WDZ-BYR-300/500V 1×1.0")
        self.check("WDZ-BYR-450/750V 1×2.5")
        self.check("WDZ-BYJS-300/500V 1×1.0")
        self.check("WDZ-BYJS-450/750V 1×2.5")
    def test_bvr_and_byjr_are_always_450_750(self):
        self.check("WDZ-BVR-450/750V 1×1.0")
        self.check("WDZ-BYJR-450/750V 1×1.0")
        self.assertEqual(self.check("WDZ-BVR-300/500V 1×1.0", "BLOCK")["findings"][0]["code"],
                         "VOLTAGE_MISMATCH")

    def test_missing_and_wrong_voltage(self):
        self.assertEqual(self.check("WDZ-RYJS 2×1.5", "BLOCK")["findings"][0]["code"], "VOLTAGE_MISSING")
        self.assertEqual(self.check("WDZ-RYJS-450/750V 2×1.5", "BLOCK")["findings"][0]["code"], "VOLTAGE_MISMATCH")

    def test_explicit_source_voltage_must_be_preserved(self):
        source = [{"row_id":"S1","raw_model":"WDZ-RYY-300/500V 2×1.0"}]
        self.check("WDZ-RYY-300/500V 2×1.0", "PASS", source)
        result = self.check("WDZ-RYY-300/300V 2×1.0", "HOLD", source)
        self.assertEqual(result["findings"][0]["code"], "VOLTAGE_SOURCE_RULE_CONFLICT")

    def test_source_conflict_is_held_not_silently_rewritten(self):
        source = [{"row_id":"S1","raw_model":"WDZ-RYJS-450/750V 2×1.5"}]
        result = self.check("WDZ-RYJS-450/750V 2×1.5", "HOLD", source)
        self.assertEqual(result["findings"][0]["code"], "VOLTAGE_SOURCE_RULE_CONFLICT")

    def test_exact_authorized_project_override(self):
        source = [{"row_id":"S1","raw_model":"PROJECT-RYJS 2×1.5"}]
        override = [{
            "source_model":"PROJECT-RYJS 2×1.5",
            "target_model":"WDZ-RYJS-450/750V 2×1.5",
            "voltage":"450/750V","authorization_ref":"AUTH-001",
            "scope":"current-batch",
        }]
        result = self.check("WDZ-RYJS-450/750V 2×1.5", "PASS", source, override)
        self.assertEqual(result["checks"][0]["expected"], "450/750V")

    def test_project_override_without_authorization_is_ignored(self):
        source = [{"row_id":"S1","raw_model":"PROJECT-RYJS 2×1.5"}]
        override = [{
            "source_model":"PROJECT-RYJS 2×1.5",
            "target_model":"WDZ-RYJS-450/750V 2×1.5",
            "voltage":"450/750V","scope":"current-batch",
        }]
        result = self.check("WDZ-RYJS-450/750V 2×1.5", "BLOCK", source, override)
        self.assertEqual(result["findings"][0]["code"], "VOLTAGE_MISMATCH")

    def test_medium_voltage_explicit_rating_is_preserved(self):
        source = [{"row_id":"S1","raw_model":"ZC-YJV-8.7/15kV 3×120"}]
        self.check("ZC-YJV-8.7/15kV 3×120", "PASS", source)

    def test_power_small_section_holds(self):
        result = self.check("WDZ-YJY 1×1.0", "HOLD")
        self.assertEqual(result["findings"][0]["code"], "VOLTAGE_POWER_SMALL_SECTION_HOLD")

    def test_auxiliary_section_does_not_replace_main_section(self):
        self.assertEqual(_section("ZC-YJV-0.6/1kV 4×1.0+1×0.75"), Decimal("1.0"))


    def test_deterministic_core_uses_same_locked_voltage_defaults(self):
        cases = [
            ("WDZ-BVR 1×1.0", "450/750V"),
            ("WDZ-BYJR 1×1.0", "450/750V"),
            ("WDZ-RV 1×1.0", "300/500V"),
            ("WDZ-RV 1×1.5", "450/750V"),
            ("WDZ-JHS 2×1.5", "300/500V"),
            ("WDZ-RYJYP 2×1.0", "300/300V"),
            ("ZC-YJV 4×25+1×16", "0.6/1kV"),
            ("WDZ-YJY 1×1.5", "0.6/1kV"),
            ("PV1-F DC1500V 1×4", "DC1500V"),
        ]
        for model, expected in cases:
            with self.subTest(model=model):
                ast = parse_model(model)
                self.assertEqual(ast.voltage, expected)
                self.assertEqual(ast.unknown_tokens, [])

    def test_wdu_prefix_is_preserved_and_voltage_family_is_recognized(self):
        ast = parse_model("WDUZA-YJY-0.6/1kV 3×4")
        self.assertEqual(ast.prefix, "WDUZA")
        self.assertEqual(ast.voltage, "0.6/1kV")
        self.assertEqual(identify_voltage_family("WDUZA-YJY-0.6/1kV 3×4"), "POWER")
    def test_small_section_power_cable_is_not_assigned_lv_voltage(self):
        ast = parse_model("WDZ-YJY 1×1.0")
        self.assertIsNone(ast.voltage)
        self.assertTrue(any(x["code"] == "VOLTAGE_UNRESOLVED" for x in validate_ast(ast)))

    def test_cat6_is_not_treated_as_power_cable(self):
        ast = parse_model("CAT6")
        self.assertEqual(ast.category, "weak-current")
        self.assertEqual(validate_ast(ast), [])

    def test_weak_current_does_not_receive_power_voltage(self):
        result = self.check("CAT6")
        self.assertEqual(result["checks"][0]["expected"], None)

if __name__ == "__main__":
    unittest.main()
