import unittest
from unittest.mock import patch
from v30core.pipeline import run_pipeline
from v30core.compat import beta2_engine_snapshot as core

class PipelineIterativeLoopIntegrationTests(unittest.TestCase):
    def test_ryy_omission_is_rechecked_and_blocks_without_unauthorized_autofix(self):
        result=run_pipeline({"batch_id":"REG-PREFIX-001","rows":[{"row_id":"RYY-1","model":"RYY2×1.0","quantity":"100","unit":"m"}]})
        loop=result["iterative_loop"]
        self.assertEqual(result["validation"]["rule_registry_alignment"]["status"],"PASS")
        self.assertEqual(result["validation"]["rule_registry_alignment"]["runtime_rule_count"],45)
        self.assertEqual(result["validation"]["golden_dataset_audit"]["status"],"PASS")
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertEqual(loop["iteration_count"],2)
        self.assertEqual(loop["release_status"],"BLOCKED")
        self.assertIn("mandatory_release_validators",loop["failed_checks"])
        self.assertEqual(loop["applied_patches"],[])
        self.assertEqual([x["case_id"] for x in loop["regression_results"]],["REG-PREFIX-001-BAD","REG-PREFIX-001-GOOD"])
        self.assertTrue(all(x["status"]=="PASS" for x in loop["regression_results"]))


    def test_registry_drift_blocks_release_tsv(self):
        payload={"batch_id":"REG-RULE-DRIFT","rows":[{"row_id":"A1","model":"ZC-YJV-0.6/1kV 1×2.5","quantity":"10","unit":"m"}]}
        with patch("v30core.pipeline.audit_runtime_alignment",
                   return_value={"status":"BLOCK","errors":[{"code":"RUNTIME_RULE_NOT_REGISTERED"}]}):
            result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("RULE_REGISTRY_ALIGNMENT_BLOCK", result["release_gate"]["errors"])

    def test_golden_dataset_drift_blocks_release_tsv(self):
        payload={"batch_id":"REG-GOLDEN-DRIFT","rows":[{"row_id":"A1","model":"ZC-YJV-0.6/1kV 1×2.5","quantity":"10","unit":"m"}]}
        with patch("v30core.pipeline.audit_golden_dataset",
                   return_value={"status":"BLOCK","findings":[{"code":"GOLDEN_QUANTITY_TOTAL_MISMATCH"}]}):
            result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("GOLDEN_DATASET_AUDIT_BLOCK", result["release_gate"]["errors"])

    def test_auxiliary_below_common_pairing_holds_release(self):
        payload={"batch_id":"PEN-AUX-REFERENCE-HOLD","rows":[{"row_id":"A1","model":"ZC-YJV-0.6/1kV 3×240+2×95","quantity":"10","unit":"m"}],
                 "auxiliary_role_overrides":[{"target_model":"ZC-YJV-0.6/1kV 3×240+2×95","roles":["N","PE"],"authorization_ref":"USER-CONFIRMED-N-PE"}]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("AUX_SECTION_BELOW_COMMON_REFERENCE", {x.get("code") for x in result["validation"]["findings"]})

    def test_four_by_ten_plus_one_by_four_is_held_by_auxiliary_gate(self):
        payload={"batch_id":"REG-4X10-1X4-AUX-HOLD","rows":[{"row_id":"AUX-4X10","model":"ZC-YJV-0.6/1kV 4×10+1×4","quantity":"18","unit":"m"}]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("AUX_SECTION_BELOW_COMMON_REFERENCE", {x.get("code") for x in result["validation"]["findings"]})
        self.assertIn("INDEPENDENT_AUX_SECTION_BELOW_COMMON_REFERENCE", {x.get("code") for x in result["validation"]["findings"]})

    def test_three_plus_two_without_roles_holds_tsv_release(self):
        payload={"batch_id":"PEN-AUX-ROLE-HOLD","rows":[{"row_id":"A1","model":"ZC-YJV-0.6/1kV 3×35+2×16","quantity":"10","unit":"m"}]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("AUXILIARY_FUNCTION_UNCONFIRMED", {x.get("code") for x in result["validation"]["findings"]})

    def test_auxiliary_oversized_is_visible_warning_not_silent_rewrite(self):
        payload={"batch_id":"PEN-AUX-OVER-WARN","rows":[{"row_id":"A1","model":"ZC-YJV-0.6/1kV 3×150+2×95","quantity":"10","unit":"m"}],
                 "auxiliary_role_overrides":[{"target_model":"ZC-YJV-0.6/1kV 3×150+2×95","roles":["N","PE"],"authorization_ref":"USER-CONFIRMED-N-PE"}]}
        result=run_pipeline(payload)
        self.assertEqual(result["validation"]["auxiliary_section_audit"]["status"],"WARN")
        self.assertIn("AUX_SECTION_OVERSIZED", {x.get("code") for x in result["validation"]["auxiliary_section_audit"]["findings"]})
        self.assertEqual(result["validation"]["auxiliary_section_audit"]["checks"][0]["model"],payload["rows"][0]["model"])

    def test_handwritten_image_batch_voltage_units_and_auxiliary_audit(self):
        payload={"batch_id":"IMG-HANDWRITTEN-20261201","rows":[
            {"row_id":"IMG-01","model":"ZC-YJV 3×35+2×16","quantity":"55","unit":"m"},
            {"row_id":"IMG-02","model":"ZC-YJV 3×16+2×10","quantity":"10","unit":"m"},
            {"row_id":"IMG-03","model":"ZC-YJV 4×10+1×4","quantity":"18","unit":"m"},
            {"row_id":"IMG-04","model":"BVR 1×6","quantity":"4","unit":"卷"},
            {"row_id":"IMG-05","model":"BVR 1×4","quantity":"4","unit":"卷"},
            {"row_id":"IMG-06","model":"BVR 1×2.5","quantity":"2","unit":"卷","remark":"地线"},
        ]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        rows={r["model"]:(r["unit"],r["quantity"]) for r in result["aggregated_rows"]}
        self.assertEqual(rows["ZC-YJV-0.6/1kV 3×35+2×16"],("m","55"))
        self.assertEqual(rows["ZC-YJV-0.6/1kV 3×16+2×10"],("m","10"))
        self.assertEqual(rows["ZC-YJV-0.6/1kV 4×10+1×4"],("m","18"))
        self.assertEqual(rows["BVR-450/750V 1×6"],("m","400"))
        self.assertEqual(rows["BVR-450/750V 1×4"],("m","400"))
        self.assertEqual(rows["BVR-450/750V 1×2.5"],("m","200"))
        codes={x.get("code") for x in result["validation"]["findings"]}
        self.assertIn("AUX_SECTION_BELOW_COMMON_REFERENCE",codes)
        self.assertIn("INDEPENDENT_AUX_SECTION_BELOW_COMMON_REFERENCE",codes)
        self.assertIn("AUXILIARY_FUNCTION_UNCONFIRMED",codes)
        self.assertGreaterEqual(result["iterative_loop"]["iteration_count"],2)

    def test_bvr_rolls_convert_to_metres_with_100m_default(self):
        result=run_pipeline({"batch_id":"REG-BVR-ROLL-100M","rows":[{"row_id":"BVR-6-ROLL","model":"BVR 1×6","quantity":"4","unit":"卷"}]})
        self.assertEqual(result["release_gate"]["status"],"RELEASED")
        self.assertEqual(result["aggregated_rows"][0]["model"],"BVR-450/750V 1×6")
        self.assertEqual(result["aggregated_rows"][0]["unit"],"m")
        self.assertEqual(result["aggregated_rows"][0]["quantity"],"400")
        source=result["aggregated_rows"][0]["source_rows"][0]
        self.assertEqual(source["original_quantity"],"4")
        self.assertEqual(source["original_unit"],"卷")
        self.assertEqual(source["quantity_after_conversion"],"400")

    def test_four_core_twisted_pair_pipeline_emits_2core_model_and_doubled_quantity(self):
        result=run_pipeline({"batch_id":"REG-TWISTED-4CORE-GOOD","rows":[{"row_id":"RYS-4","model":"WDZBN-B1-RYS-4×1.5","quantity":"12085.15","unit":"m"}]})
        self.assertEqual(result["release_gate"]["status"],"RELEASED")
        self.assertIn("WDZBN-RYS-B1-300/300V 2×1.5\tm\t24170.3",result["tsv5"])
        self.assertNotIn("2×2×",result["tsv5"])
        self.assertEqual(result["validation"]["twisted_pair_independent_findings"],[])
        self.assertEqual(result["validation"]["model_quantity_separation_findings"],[])

    def test_independent_validator_blocks_nested_2x2_model_at_release_gate(self):
        original=core.run_pipeline
        def corrupt_model(payload):
            result=original(payload)
            for group in result["aggregated_rows"]:
                if "RYS" in group["model"]:
                    group["model"]="WDZBN-RYS-B1-300/300V 2×2×1.5"
            return result
        payload={"batch_id":"REG-TWISTED-4CORE-BAD","rows":[{"row_id":"RYS-4","model":"WDZBN-B1-RYS-4×1.5","quantity":"10","unit":"m"}]}
        with patch("v30core.pipeline.core.run_pipeline",side_effect=corrupt_model):
            result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("INDEPENDENT_TWISTED_MODEL_STRUCTURE_INVALID",{x.get("code") for x in result["validation"]["findings"]})
    def test_cross_field_model_quantity_audit_mutation_blocks_release(self):
        original=core.run_pipeline
        def corrupt_audit(payload):
            result=original(payload)
            result["source_rows"][0]["model_rule_audit"]["factor"]="2"
            return result
        payload={"batch_id":"REG-MODEL-QUANTITY-SEPARATION-BAD","rows":[{"row_id":"A1","model":"ZC-YJV-0.6/1kV 1×2.5","quantity":"10","unit":"m"}]}
        with patch("v30core.pipeline.core.run_pipeline",side_effect=corrupt_audit):
            result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("MODEL_RULE_MUTATES_QUANTITY_FIELD",{x.get("code") for x in result["validation"]["findings"]})
    def test_quantity_breakdown_evidence_is_preserved_and_passes_loop(self):
        evidence={"components":["36","28"],"operator":"sum","stated_total":"64","unit":"m","source_type":"handwritten_calculation","source_ref":"image-row-2"}
        payload={"batch_id":"REG-QUANTITY-EVIDENCE-GOOD","rows":[{"row_id":"Q2","model":"ZC-YJV-0.6/1kV 1×2.5","quantity":"64","unit":"m","quantity_evidence":evidence,"quantity_evidence_required":True}]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"RELEASED")
        self.assertEqual(result["validation"]["quantity_evidence_findings"],[])
        self.assertEqual(result["validation"]["quantity_evidence_independent_findings"],[])
        self.assertEqual(result["source_rows"][0]["quantity_evidence"],evidence)
        self.assertEqual(result["aggregated_rows"][0]["source_rows"][0]["quantity_evidence"],evidence)

    def test_quantity_breakdown_mismatch_blocks_loop_and_tsv(self):
        evidence={"components":["36","27"],"operator":"sum","stated_total":"64","unit":"m","source_type":"handwritten_calculation","source_ref":"image-row-2"}
        payload={"batch_id":"REG-QUANTITY-EVIDENCE-BAD","rows":[{"row_id":"Q2","model":"ZC-YJV-0.6/1kV 1×2.5","quantity":"64","unit":"m","quantity_evidence":evidence,"quantity_evidence_required":True}]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("QUANTITY_EVIDENCE_SUM_MISMATCH",{x.get("code") for x in result["validation"]["findings"]})
        self.assertGreaterEqual(result["iterative_loop"]["iteration_count"],2)
    def test_quantity_evidence_required_but_missing_holds_release(self):
        payload={"batch_id":"REG-QUANTITY-EVIDENCE-MISSING","rows":[{"row_id":"Q2","model":"ZC-YJV-0.6/1kV 1×2.5","quantity":"64","unit":"m","quantity_evidence_required":True}]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("QUANTITY_EVIDENCE_MISSING",{x.get("code") for x in result["validation"]["findings"]})
        self.assertGreaterEqual(result["iterative_loop"]["iteration_count"],2)
if __name__=="__main__": unittest.main()
