import unittest
from decimal import Decimal
from pathlib import Path

from tools.v31.pipeline import run_pipeline
from tools.v31.npe_pen_validator import validate_npe_pen
from tools.v31.twisted_pair_validator import apply_twisted_pair, validate_ryjsp
from tools.v31.byj_circuit_validator import expand_byj_circuit
from tools.v31.color_phase_validator import validate_color_phase, validate_color_segments, allocate_phase_roles
from tools.v31.provenance import validate_authorized_patch, canonical_fingerprint

ROOT=Path(__file__).resolve().parents[2]

class V31NewRuleIntegrationTests(unittest.TestCase):
    def test_npe_pe_reference_passes_only_with_explicit_roles(self):
        row={"model":"ZC-YJV-0.6/1kV 3×35+2×16","source_row_ids":["N1"],"auxiliary_conductor_roles":["N","PE"]}
        self.assertEqual(validate_npe_pen([row])["status"],"PASS")
        missing=dict(row); missing.pop("auxiliary_conductor_roles")
        self.assertEqual(validate_npe_pen([missing])["status"],"HOLD")

    def test_pen_is_held_until_dedicated_criteria_exist(self):
        row={"model":"ZC-YJV-0.6/1kV 3×35+1×16","auxiliary_conductor_roles":["PEN"]}
        result=validate_npe_pen([row])
        self.assertIn("PEN_CRITERIA_NOT_CONFIGURED",{x["code"] for x in result["findings"]})

    def test_twisted_pair_quantity_4_and_7_core(self):
        for count,factor in [(4,2),(7,4)]:
            row={"row_id":f"T{count}","model":f"RYJS-300/300V {count}×1.5","quantity":Decimal("10")}
            output,findings=apply_twisted_pair(row)
            self.assertEqual(findings,[])
            self.assertEqual(output[0]["quantity"],Decimal("10")*factor)
            self.assertEqual(output[0]["twisted_pair_structure"],f"{factor}×1.5")

    def test_ryjsp_requires_pairs_times_two_times_section(self):
        self.assertEqual(validate_ryjsp("RYJSP-300/300V 2×2×1.5"),[])
        self.assertTrue(validate_ryjsp("RYJSP-300/300V 2×1.5"))

    def test_byj_three_single_core_expands_and_conserves_circuit_length(self):
        row={"row_id":"B1","model":"WDZC-BYJ-450/750V 3×2.5","quantity":Decimal("20"),"remark":""}
        outputs,findings=expand_byj_circuit(row)
        self.assertEqual(findings,[])
        self.assertEqual(len(outputs),3)
        self.assertTrue(all("1×2.5" in x["model"] for x in outputs))
        self.assertEqual(sum((x["quantity"] for x in outputs),Decimal(0)),Decimal("60"))

    def test_color_order_and_segment_total(self):
        good={"row_id":"C1","quantity":"100","conductor_colors":["棕","黑","灰","蓝","黄绿双色"]}
        self.assertEqual(validate_color_phase(good),[])
        self.assertEqual([x["role"] for x in allocate_phase_roles(good)],["L1","L2","L3","N","PE"])
        bad={**good,"conductor_colors":["灰","黑","棕","蓝","黄绿双色"]}
        self.assertIn("PHASE_COLOR_ORDER_INVALID",{x["code"] for x in validate_color_phase(bad)})
        self.assertEqual(validate_color_segments({"row_id":"C2","quantity":"100","color_segments":{"黄":"40","绿":"60"}}),[])
        self.assertTrue(validate_color_segments({"row_id":"C2","quantity":"100","color_segments":{"黄":"40","绿":"50"}}))

    def test_patch_requires_authorization_and_exact_row_scope(self):
        source={"row_id":"R1","raw_model":"YJV 3×2.5"}
        patch={"authorization_ref":"decision-1","actor":"user","scope":"single-row","reason":"confirmed correction","source_row_id":"R1","field":"remark","new_value":"confirmed"}
        event={"event_id":"decision-1","event_hash":"a"*64,"decision_status":"CONFIRMED","actor":"user","scope":"single-row"}
        self.assertEqual(validate_authorized_patch(patch,source,[event])["status"],"AUTHORIZED")
        invalid={**patch,"source_row_id":"R2"}
        self.assertEqual(validate_authorized_patch(invalid,source,[event])["code"],"PATCH_SCOPE_ROW_MISMATCH")
        self.assertEqual(validate_authorized_patch(patch,source,[])["code"],"PATCH_AUTHORIZATION_NOT_IN_DECISION_LOG")

    def test_pipeline_runs_all_rules_and_emits_provenance(self):
        rows=[
          {"row_id":"N1","raw_model":"ZC-YJV-0.6/1kV 3×35+2×16","quantity":"20","unit":"m","auxiliary_conductor_roles":["N","PE"]},
          {"row_id":"T1","raw_model":"RYJS 4×1.5","quantity":"10","unit":"m"},
          {"row_id":"B1","raw_model":"WDZC-BYJ 3×2.5","quantity":"20","unit":"m"},
          {"row_id":"C1","raw_model":"BV 3×2.5","quantity":"100","unit":"m","conductor_colors":["棕","黑","灰","蓝","黄绿双色"]},
        ]
        result=run_pipeline(ROOT,rows,execution_id="V31-TEST-001")
        self.assertEqual(result["status"],"PASS",result.get("findings"))
        self.assertEqual(result["provenance"]["source_row_count"],4)
        self.assertEqual(len(result["provenance"]["rows"]),6)
        self.assertEqual(result["provenance"]["execution_id"],"V31-TEST-001")
        self.assertEqual(result["audit"]["npe_pen"]["status"],"PASS")
        self.assertTrue(any(x["rule_trace"] for x in result["provenance"]["rows"]))

if __name__=="__main__":
    unittest.main()
