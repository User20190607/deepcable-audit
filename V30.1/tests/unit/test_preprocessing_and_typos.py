import unittest

from v30core.compat.beta2_engine_snapshot import canonical_model, parse_model, preprocess_model_text
from v30core.pipeline import run_pipeline


class TestPreprocessingAndTypos(unittest.TestCase):
    def test_strip_installation_suffixes_and_leading_plus(self):
        cleaned, audit = preprocess_model_text("+WDAZN-YJY-0.6/1KV-3X95 CT")
        self.assertEqual(cleaned, "WDZAN-YJY-0.6/1KV-3X95")
        self.assertTrue(audit.get("leading_plus"))
        self.assertEqual(audit.get("installation_suffixes"), ["CT"])
        self.assertEqual(audit.get("prefix_typo_fixed"), "WDAZN->WDZAN")

        ast = parse_model("WDZCN-YJY-0.6/1kV-4X10 SC50")
        self.assertEqual(canonical_model(ast), "WDZCN-YJY-0.6/1kV 4×10")
        self.assertEqual(ast.unknown_tokens, [])

    def test_yjrv_and_special_product_mappings(self):
        cases = [
            ("YJRV-0.6/1kV 1*185", "YJVR-0.6/1kV 1×185"),
            ("ZA-YJRV-0.6/1kV 3*150+1*70", "ZA-YJVR-0.6/1kV 3×150+1×70"),
            ("YJ(F)E-0.6/1kV 5*10", "WDZ-YJ(F)Y-0.6/1kV 5×10"),
            ("WDZ-WDZ-YJ(F)E-0.6/1kV 5*10", "WDZ-YJ(F)Y-0.6/1kV 5×10"),
            ("YJFER-0.6/1kV 3*2.5", "YJ(F)YR-0.6/1kV 3×2.5"),
            ("WDZ-YJFER-0.6/1kV 3*2.5", "YJ(F)YR-0.6/1kV 3×2.5"),
            ("N-NH-YJLV-0.6/1kV 3*4", "N-YJLV-0.6/1kV 3×4"),
        ]
        for raw, expected in cases:
            ast = parse_model(raw)
            self.assertEqual(ast.unknown_tokens, [], msg=f"{raw}: {ast.unknown_tokens}")
            self.assertEqual(canonical_model(ast), expected, msg=raw)

    def test_fix_06_1v_voltage_typo(self):
        ast = parse_model("WDZCN-YJY-0.6/1V-4X4 SC20")
        self.assertEqual(canonical_model(ast), "WDZCN-YJY-0.6/1kV 4×4")
        self.assertEqual(ast.unknown_tokens, [])

    def test_unicode_mm2_unit_suffix(self):
        self.assertEqual(canonical_model(parse_model("BVR-2.5m㎡")), "BVR-450/750V 1×2.5")
        self.assertEqual(canonical_model(parse_model("WDZ-YJY-4*25+1*16m㎡")), "WDZ-YJY-0.6/1kV 4×25+1×16")
        self.assertEqual(canonical_model(parse_model("RVS-2*1.5m㎡")), "RVS-300/300V 2×1.5")

    def test_suspect_prefix_dzcn_stays_hold_with_suggestion(self):
        result = run_pipeline({
            "batch_id": "TEST-DZCN",
            "rows": [{"row_id": "R09", "model": "DZCN-YJY-0.6/1kV-3X4 SC25", "unit": "米", "quantity": "15"}],
        })
        row = result["source_rows"][0]
        self.assertEqual(row["status"], "HOLD")
        self.assertEqual(row["findings"][0]["code"], "UNKNOWN_TOKENS")
        self.assertEqual(row["findings"][0].get("suggested_prefix_fixes"), ["DZCN->WDZCN"])
        self.assertEqual(row["preprocessing_audit"].get("installation_suffixes"), ["SC25"])

    def test_batch_with_conduits_and_typos_aggregates_cleanly(self):
        rows = [
            {"row_id": "R01", "model": "WDZCN-YJY-0.6/1kV-4X10 SC40", "unit": "米", "quantity": "60"},
            {"row_id": "R02", "model": "WDZCN-YJY-0.6/1V-4X4 SC20", "unit": "米", "quantity": "180"},
            {"row_id": "R03", "model": "WDZCN-YJY-0.6/1kV-4X10 SC50", "unit": "米", "quantity": "275"},
            {"row_id": "R08", "model": "WDZCN-YJY-0.6/1kV-4X4 SC25", "unit": "米", "quantity": "15"},
            {"row_id": "R10", "model": "WDAZN-YJY-0.6/1KV-4 X95", "unit": "米", "quantity": "40"},
            {"row_id": "R11", "model": "+WDAZN-YJY-0.6/1KV-3X95 CT", "unit": "米", "quantity": "40"},
        ]
        result = run_pipeline({"batch_id": "TEST-PREP-BATCH", "rows": rows})
        self.assertEqual(result["release_gate"]["status"], "RELEASED")
        by_model = {g["model"]: g["quantity"] for g in result["aggregated_rows"]}
        self.assertEqual(by_model["WDZCN-YJY-0.6/1kV 4×10"], "335")
        self.assertEqual(by_model["WDZCN-YJY-0.6/1kV 4×4"], "195")
        self.assertEqual(by_model["WDZAN-YJY-0.6/1kV 4×95"], "40")
        self.assertEqual(by_model["WDZAN-YJY-0.6/1kV 3×95"], "40")


if __name__ == "__main__":
    unittest.main()
