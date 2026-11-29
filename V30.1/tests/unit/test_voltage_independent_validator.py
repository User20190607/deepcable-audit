import unittest
from v30core.validation.voltage_independent_validator import validate_voltage_completeness_independently

class IndependentVoltageAuditTests(unittest.TestCase):
    def test_independent_audit_passes_locked_profiles(self):
        rows = [
            {"model":"WDZ-RVV-300/500V 2×1.5","source_row_ids":["A"]},
            {"model":"WDZ-RYJSP-300/300V 1×2×1.0","source_row_ids":["B"]},
            {"model":"WDZ-BVR-450/750V 1×1.0","source_row_ids":["C"]},
            {"model":"ZC-YJV-0.6/1kV 4×25+1×16","source_row_ids":["D"]},
        ]
        source = [
            {"row_id":"A","raw_model":"WDZ-RVV-300/500V 2×1.5"},
            {"row_id":"B","raw_model":"WDZ-RYJSP-300/300V 1×2×1.0"},
            {"row_id":"C","raw_model":"WDZ-BVR-450/750V 1×1.0"},
            {"row_id":"D","raw_model":"ZC-YJV-0.6/1kV 4×25+1×16"},
        ]
        self.assertEqual(validate_voltage_completeness_independently(rows, source), [])

    def test_independent_audit_catches_wrong_family_voltage(self):
        rows = [{"model":"WDZ-RYJS-450/750V 2×1.5","source_row_ids":[]}]
        findings = validate_voltage_completeness_independently(rows)
        self.assertEqual(findings[0]["code"], "INDEPENDENT_VOLTAGE_MISMATCH")

    def test_independent_audit_catches_missing_voltage(self):
        rows = [{"model":"WDZ-RYJS 2×1.5","source_row_ids":[]}]
        findings = validate_voltage_completeness_independently(rows)
        self.assertEqual(findings[0]["code"], "INDEPENDENT_VOLTAGE_MISSING")

    def test_independent_audit_checks_thresholds(self):
        rows = [{"model":"WDZ-BYJ-300/500V 1×1.5","source_row_ids":[]}]
        findings = validate_voltage_completeness_independently(rows)
        self.assertEqual(findings[0]["code"], "INDEPENDENT_VOLTAGE_MISMATCH")

    def test_independent_audit_respects_explicit_medium_voltage(self):
        rows = [{"model":"ZC-YJV-8.7/15kV 3×120","source_row_ids":["M"]}]
        source = [{"row_id":"M","raw_model":"ZC-YJV-8.7/15kV 3×120"}]
        self.assertEqual(validate_voltage_completeness_independently(rows, source), [])

if __name__ == "__main__":
    unittest.main()
