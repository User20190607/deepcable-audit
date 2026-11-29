import unittest
from v30core.validation.voltage_matrix import validate_voltage_matrix, identify_voltage_family

class VoltageMatrixTests(unittest.TestCase):
    def test_byj_missing_voltage_blocks(self):
        r=validate_voltage_matrix([{"model":"WDZBN-BYJ-B1 1×2.5"}])
        self.assertEqual(r["status"],"BLOCK")
        self.assertEqual(r["findings"][0]["code"],"VOLTAGE_MISSING")

    def test_byj_450_750_passes(self):
        r=validate_voltage_matrix([{"model":"WDZBN-BYJ-B1-450/750V 1×2.5"}])
        self.assertEqual(r["status"],"PASS")

    def test_other_ryjsp_voltage_does_not_inherit_project_exception(self):
        r=validate_voltage_matrix([{"model":"WDZCN-RYJSP-B1-300/300V 1×2×1.5"}])
        self.assertEqual(r["findings"][0]["code"],"VOLTAGE_EVIDENCE_MISSING")

    def test_byj_mismatch_blocks(self):
        r=validate_voltage_matrix([{"model":"WDZBN-BYJ-B1-300/300V 1×2.5"}])
        self.assertEqual(r["findings"][0]["code"],"VOLTAGE_MISMATCH")

    def test_unresolved_family_holds_instead_of_guessing(self):
        r=validate_voltage_matrix([{"model":"WDZCN-RYJS-B1-300/500V 2×1.5"}])
        self.assertEqual(r["findings"][0]["code"],"VOLTAGE_EVIDENCE_MISSING")
        self.assertEqual(r["findings"][0]["severity"],"HOLD")

    def test_rs485_project_mapping_is_scoped_and_recognized(self):
        self.assertEqual(identify_voltage_family("WDZN-RYJSP-300/300V 1×2×1"),"RYJSP")
        r=validate_voltage_matrix([{"model":"WDZN-RYJSP-300/300V 1×2×1"}])
        self.assertEqual(r["status"],"PASS")

if __name__=="__main__": unittest.main()
