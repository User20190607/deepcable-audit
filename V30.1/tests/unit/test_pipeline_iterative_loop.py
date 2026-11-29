import unittest
from v30core.pipeline import run_pipeline

class PipelineIterativeLoopIntegrationTests(unittest.TestCase):
    def test_ryy_omission_is_rechecked_and_blocks_without_unauthorized_autofix(self):
        result=run_pipeline({"batch_id":"REG-PREFIX-001","rows":[{"row_id":"RYY-1","model":"RYY2×1.0","quantity":"100","unit":"m"}]})
        loop=result["iterative_loop"]
        self.assertEqual(result["validation"]["rule_registry_alignment"]["status"],"PASS")
        self.assertEqual(result["validation"]["rule_registry_alignment"]["runtime_rule_count"],37)
        self.assertEqual(result["validation"]["golden_dataset_audit"]["status"],"PASS")
        self.assertEqual(result["release_gate"]["status"],"BLOCKED")
        self.assertIsNone(result["tsv5"])
        self.assertEqual(loop["iteration_count"],2)
        self.assertEqual(loop["release_status"],"BLOCKED")
        self.assertIn("mandatory_release_validators",loop["failed_checks"])
        self.assertEqual(loop["applied_patches"],[])
        self.assertEqual([x["case_id"] for x in loop["regression_results"]],["REG-PREFIX-001-BAD","REG-PREFIX-001-GOOD"])
        self.assertTrue(all(x["status"]=="PASS" for x in loop["regression_results"]))

if __name__=="__main__": unittest.main()
