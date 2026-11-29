import unittest
from v30core.validation.voltage_matrix import validate_voltage_matrix, identify_voltage_family

class VoltageMatrixTests(unittest.TestCase):
    def test_byj_section_threshold_1mm(self):
        r=validate_voltage_matrix([{"model":"WDZBN-BYJ-B1-300/500V 1×1.0"}])
        self.assertEqual(r["status"],"PASS")

    def test_byj_section_threshold_25mm(self):
        r=validate_voltage_matrix([{"model":"WDZBN-BYJ-B1-450/750V 1×2.5"}])
        self.assertEqual(r["status"],"PASS")

    def test_byj_missing_voltage_blocks(self):
        r=validate_voltage_matrix([{"model":"WDZBN-BYJ-B1 1×2.5"}])
        self.assertEqual(r["findings"][0]["code"],"VOLTAGE_MISSING")

    def test_byj_wrong_voltage_blocks(self):
        r=validate_voltage_matrix([{"model":"WDZBN-BYJ-B1-300/500V 1×2.5"}])
        self.assertEqual(r["findings"][0]["code"],"VOLTAGE_MISMATCH")

    def test_ryjs_and_rys_are_300_300v(self):
        rows=[{"model":"WDZCN-RYJS-B1-300/300V 2×1.5"},{"model":"WDZBN-RYS-B1-300/300V 2×1.5"}]
        self.assertEqual(validate_voltage_matrix(rows)["status"],"PASS")

    def test_ryjy_and_ryy_are_300_500v(self):
        rows=[{"model":"WDZBN-RYJY-B1-300/500V 2×1.5"},{"model":"WDZBN-RYY-B1-300/500V 2×1.5"}]
        self.assertEqual(validate_voltage_matrix(rows)["status"],"PASS")

    def test_ryjsp_prompt_default_300_300v(self):
        self.assertEqual(identify_voltage_family("WDZCN-RYJSP-B1-300/300V 1×2×1.5"),"RYJSP")
        self.assertEqual(validate_voltage_matrix([{"model":"WDZCN-RYJSP-B1-300/300V 1×2×1.5"}])["status"],"PASS")

    def test_yjv_yjy_default_06_1kv(self):
        rows=[{"model":"ZC-YJV-0.6/1kV 3×70+1×35"},{"model":"WDZB-YJY-0.6/1kV 3×4"}]
        self.assertEqual(validate_voltage_matrix(rows)["status"],"PASS")

    def test_explicit_mismatch_blocks(self):
        r=validate_voltage_matrix([{"model":"WDZCN-RYJS-B1-450/750V 2×1.5"}])
        self.assertEqual(r["findings"][0]["code"],"VOLTAGE_MISMATCH")

if __name__=="__main__": unittest.main()
