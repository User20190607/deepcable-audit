import unittest

from v30core.compat.beta2_engine_snapshot import canonical_model, parse_model
from v30core.pipeline import run_pipeline


class TestStandardsPrefixesArmorAndControl(unittest.TestCase):
    def test_gbt19666_prefixes_and_b1_b2_grades(self):
        self.assertEqual(canonical_model(parse_model("N-YJV22-0.6/1kV 4*25+1*16")), "N-YJV22-0.6/1kV 4×25+1×16")
        self.assertEqual(canonical_model(parse_model("ZAN-YJV22-0.6/1kV 4*95+1*50")), "ZAN-YJV22-0.6/1kV 4×95+1×50")
        self.assertEqual(canonical_model(parse_model("B1-WDZBN-YJY22-0.6/1kV 4*120+1*70")), "WDZBN-YJY22-B1-0.6/1kV 4×120+1×70")
        self.assertEqual(canonical_model(parse_model("WDZB2N-YJY-0.6/1kV 5*6")), "WDZB2N-YJY-0.6/1kV 5×6")

    def test_armor_and_sheath_codes_gbt2952_12706(self):
        for raw, expected in [
            ("ZA-VV62-0.6/1kV 1*16", "ZA-VV62-0.6/1kV 1×16"),
            ("ZC-YJV63-26/35kV 1*120", "ZC-YJV63-26/35kV 1×120"),
            ("ZA-VV72-0.6/1kV 1*16", "ZA-VV72-0.6/1kV 1×16"),
            ("ZC-YJLHV22-0.6/1kV 4*50", "ZC-YJLHV22-0.6/1kV 4×50"),
            ("ZC-YJLHY23-26/35kV 3*500", "ZC-YJLHY23-26/35kV 3×500"),
            ("VLV22-0.6/1kV 3*70+1*35", "VLV22-0.6/1kV 3×70+1×35"),
        ]:
            ast = parse_model(raw)
            self.assertEqual(ast.unknown_tokens, [], msg=f"Unexpected unknown_tokens for {raw}: {ast.unknown_tokens}")
            self.assertEqual(canonical_model(ast), expected)

    def test_control_cable_shield_and_armor_gbt9330(self):
        rows = [
            {"row_id": "C1", "model": "ZA-KVVP2-22-450/750V 14*2.5", "unit": "m", "quantity": "100"},
            {"row_id": "C2", "model": "ZA-kVVRP92-450/750V 2*2.5", "unit": "m", "quantity": "50"},
            {"row_id": "C3", "model": "ZA-KYJVP2-32-450/750V 2*2.5", "unit": "m", "quantity": "80"},
            {"row_id": "C4", "model": "WDZAN-KYJYRP23-450/750V 10*1.5", "unit": "m", "quantity": "60"},
            {"row_id": "C5", "model": "KVVP4-450/750V 4*1.5", "unit": "m", "quantity": "40"},
        ]
        result = run_pipeline({"batch_id": "TEST-GBT9330", "rows": rows})
        self.assertEqual(result["release_gate"]["status"], "RELEASED")
        models = [r["model"] for r in result["source_rows"]]
        self.assertEqual(models, [
            "ZA-KVVP2-22-450/750V 14×2.5",
            "ZA-KVVRP92-450/750V 2×2.5",
            "ZA-KYJVP2-32-450/750V 2×2.5",
            "WDZAN-KYJYRP23-450/750V 10×1.5",
            "KVVP4-450/750V 4×1.5",
        ])

    def test_yjy_prefix_completion_and_armor_mapping(self):
        cases = [
            ("YJY-0.6/1kV 3*6+1*4", "WDZ-YJY-0.6/1kV 3×6+1×4"),
            ("ZA-YJY-0.6/1kV 3*50", "WDZA-YJY-0.6/1kV 3×50"),
            ("ZC-YJY-0.6/1kV 4*16", "WDZC-YJY-0.6/1kV 4×16"),
            ("N-YJY-0.6/1kV 4*4", "WDZN-YJY-0.6/1kV 4×4"),
            ("ZAN-YJY23-0.6/1kV 3*4", "WDZAN-YJY23-0.6/1kV 3×4"),
            ("YJY22-0.6/1kV 3*4", "WDZ-YJY23-0.6/1kV 3×4"),
            ("WDZA-YJY22-0.6/1kV 3*50", "WDZA-YJY23-0.6/1kV 3×50"),
            ("WDZ-YJV-0.6/1kV 3*6", "WDZ-YJY-0.6/1kV 3×6"),
            ("WDZA-YJV-0.6/1kV 3*50", "WDZA-YJY-0.6/1kV 3×50"),
            ("WDZN-YJV-0.6/1kV 4*4", "WDZN-YJY-0.6/1kV 4×4"),
            ("WDZAN-YJV23-0.6/1kV 3*4", "WDZAN-YJY23-0.6/1kV 3×4"),
            ("WDZB-YJV-0.6/1kV 5*10", "WDZB-YJY-0.6/1kV 5×10"),
            ("WDZB-YJV22-0.6/1kV 5*10", "WDZB-YJY23-0.6/1kV 5×10"),
        ]
        for raw, expected in cases:
            ast = parse_model(raw)
            self.assertEqual(ast.unknown_tokens, [], msg=f"{raw}: {ast.unknown_tokens}")
            self.assertEqual(canonical_model(ast), expected, msg=raw)

        result = run_pipeline({"batch_id": "TEST-N-YJLV-VALID", "rows": [
            {"row_id": "AL1", "model": "N-YJLV-0.6/1kV 3*4", "unit": "m", "quantity": "10"}
        ]})
        self.assertEqual(result["source_rows"][0]["status"], "PASS")
        self.assertEqual(result["source_rows"][0]["model"], "N-YJLV-0.6/1kV 3×4")

    def test_authorized_control_cable_material_exclusion_mappings(self):
        cases = [
            ("WDZ-KYJV-450/750V 4*1.5", "WDZ-KYJY-450/750V 4×1.5"),
            ("WDZA-KYJVP-450/750V 4*1.5", "WDZA-KYJYP-450/750V 4×1.5"),
            ("WDZB-KYJVP2-450/750V 4*1.5", "WDZB-KYJYP2-450/750V 4×1.5"),
            ("WDZA-KYJVP3-450/750V 4*1.5", "WDZA-KYJYP3-450/750V 4×1.5"),
            ("WDZA-KYJVP4-450/750V 4*1.5", "WDZA-KYJYP4-450/750V 4×1.5"),
            ("WDZN-KYJV22-450/750V 4*1.5", "WDZN-KYJY23-450/750V 4×1.5"),
            ("WDZAN-KYJV32-450/750V 4*1.5", "WDZAN-KYJY33-450/750V 4×1.5"),
            ("WDZBN-KYJVP2-22-450/750V 4*1.5", "WDZBN-KYJYP2-23-450/750V 4×1.5"),
        ]
        for raw, expected in cases:
            result = run_pipeline({"batch_id":"TEST-CONTROL-MATERIAL-MAP","rows":[{"row_id":"CM1","model":raw,"unit":"m","quantity":"10"}]})
            self.assertEqual(result["source_rows"][0]["model"], expected, msg=raw)
        for raw in ("KYJV-450/750V 4*1.5", "ZA-KYJV-450/750V 4*1.5", "ZB-KYJV-450/750V 4*1.5", "N-KYJV-450/750V 4*1.5"):
            result = run_pipeline({"batch_id":"TEST-CONTROL-MAP-NEGATIVE","rows":[{"row_id":"CM2","model":raw,"unit":"m","quantity":"10"}]})
            self.assertNotIn("KYJY", result["source_rows"][0]["model"], msg=raw)

    def test_merged_gb_validation_rules(self):
        cases = [
            ("WDZB-KYJV-450/750V 4*1.5", "HOLD", "HALOGEN_FREE_PVC_CONFLICT"),
            ("WDZA-KYJV-450/750V 4*1.5", "HOLD", "HALOGEN_FREE_PVC_CONFLICT"),
            ("WDZAN-KYJVRP-450/750V 4*1.5", "HOLD", "HALOGEN_FREE_PVC_CONFLICT"),
            ("WDZBN-KYJVP22-450/750V 2*2.5", "HOLD", "HALOGEN_FREE_PVC_CONFLICT"),
            ("ZA-YJV22-0.6/1kV 1*16", "HOLD", "SINGLE_CORE_MAGNETIC_ARMOR"),
            ("RVSP22-300/500V 4*1.5", "HOLD", "WIRE_OR_CORD_ARMOR_CONFLICT"),
            ("WDZB2N-YJY-0.6/1kV 5*6", "WARN", "NONSTANDARD_GRADE_PREFIX_COMPOUND"),
        ]
        for raw, expected_status, expected_code in cases:
            res = run_pipeline({"batch_id": "TEST-MERGED-RULES", "rows": [{"row_id": "T1", "model": raw, "unit": "m", "quantity": "10"}]})
            row = res["source_rows"][0]
            self.assertEqual(row["status"], expected_status, msg=f"{raw} -> {row['findings']}")
            codes = [f["code"] for f in row["findings"]]
            self.assertIn(expected_code, codes, msg=f"{raw} -> {codes}")

        for raw, expected in [
            ("YJY22-0.6/1kV 3*4", "WDZ-YJY23-0.6/1kV 3×4"),
            ("WDZA-YJY22-0.6/1kV 4*4", "WDZA-YJY23-0.6/1kV 4×4"),
        ]:
            corrected = run_pipeline({"batch_id": "TEST-YJY22-CORRECTION", "rows": [
                {"row_id": "Y1", "model": raw, "unit": "m", "quantity": "10"}
            ]})
            self.assertEqual(corrected["source_rows"][0]["status"], "PASS")
            self.assertEqual(corrected["source_rows"][0]["model"], expected)

        res_v = run_pipeline({"batch_id": "TEST-VOLT-NORM", "rows": [{"row_id": "V1", "model": "N-NH-RVSP-0.3/0.5kV 2*2.5", "unit": "m", "quantity": "10"}]})
        self.assertEqual(res_v["source_rows"][0]["status"], "PASS")
        self.assertEqual(res_v["source_rows"][0]["model"], "N-RVSP-300/500V 2×2.5")


if __name__ == "__main__":
    unittest.main()

    def test_yje_to_yjy_authorized_mapping_and_prefix_completion(self):
        cases = [
            ("YJE-0.6/1kV 3*6", "WDZ-YJY-0.6/1kV 3×6"),
            ("N-YJE-0.6/1kV 4*4", "WDZN-YJY-0.6/1kV 4×4"),
            ("ZA-YJE-0.6/1kV 3*50", "WDZA-YJY-0.6/1kV 3×50"),
            ("ZAN-YJE23-0.6/1kV 3*4", "WDZAN-YJY23-0.6/1kV 3×4"),
            ("WDZB-YJE-0.6/1kV 5*10", "WDZB-YJY-0.6/1kV 5×10"),
        ]
        for raw, expected in cases:
            ast = parse_model(raw)
            self.assertEqual(ast.unknown_tokens, [], msg=f"{raw}: {ast.unknown_tokens}")
            self.assertEqual(canonical_model(ast), expected, msg=raw)
