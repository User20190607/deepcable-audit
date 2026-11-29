import unittest
from unittest.mock import patch
from v30core.pipeline import run_pipeline

class PipelineIterativeLoopIntegrationTests(unittest.TestCase):
    def test_ryy_omission_is_rechecked_and_blocks_without_unauthorized_autofix(self):
        result=run_pipeline({"batch_id":"REG-PREFIX-001","rows":[{"row_id":"RYY-1","model":"RYY2×1.0","quantity":"100","unit":"m"}]})
        loop=result["iterative_loop"]
        self.assertEqual(result["validation"]["rule_registry_alignment"]["status"],"PASS")
        self.assertEqual(result["validation"]["rule_registry_alignment"]["runtime_rule_count"],41)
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

    def test_auxiliary_undersized_blocks_tsv_release(self):
        payload={"batch_id":"PEN-AUX-UNDER","rows":[{"row_id":"A1","model":"ZC-YJV-0.6/1kV 3×240+2×100","quantity":"10","unit":"m"}],
                 "auxiliary_role_overrides":[{"target_model":"ZC-YJV-0.6/1kV 3×240+2×100","roles":["N","PE"],"authorization_ref":"USER-CONFIRMED-N-PE"}]}
        result=run_pipeline(payload)
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertIn("AUX_SECTION_UNDERSIZED", {x.get("code") for x in result["validation"]["findings"]})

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

if __name__=="__main__": unittest.main()
