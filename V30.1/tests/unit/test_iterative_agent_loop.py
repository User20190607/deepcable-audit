import unittest
from v30core.iterative_agent_loop import run_iterative_loop, LoopConfig

class IterativeAgentLoopV1Tests(unittest.TestCase):
    def test_second_iteration_refines_then_revalidates(self):
        calls = {"n": 0}
        def validator(result):
            calls["n"] += 1
            if result.get("reviewed_metadata") != "approved":
                return [{"code":"METADATA_REVIEW_REQUIRED","severity":"HOLD","authorized_patch":{"path":"reviewed_metadata","before":None,"after":"approved","authorization_ref":"TEST-APPROVAL-001"}}]
            return []
        out = run_iterative_loop({"source_rows":[{"row_id":"A"}],"reviewed_metadata":None}, [("metadata_gate",validator)], lambda _: [{"case_id":"REG-PREFIX-001","status":"PASS"}], LoopConfig(max_iterations=3))
        self.assertEqual(out.status,"RELEASED"); self.assertEqual(out.state.iteration,2)
        self.assertEqual(len(out.state.applied_patches),1); self.assertEqual(calls["n"],2)
    def test_unresolved_blocker_stops_after_two_unchanged_rounds(self):
        out = run_iterative_loop({"source_rows":[{"row_id":"A"}]}, [("hard_gate",lambda _:[{"code":"RYY_PREFIX_MISSING","severity":"BLOCK"}])], lambda _:[{"case_id":"REG-PREFIX-001","status":"PASS"}], LoopConfig(max_iterations=4,max_no_improvement_rounds=2))
        self.assertEqual(out.status,"BLOCKED"); self.assertEqual(out.state.iteration,2)
    def test_failed_regression_prevents_release(self):
        out = run_iterative_loop({"source_rows":[]},[("clean",lambda _:[])],lambda _:[{"case_id":"REG-PREFIX-001","status":"FAIL"}])
        self.assertEqual(out.status,"HOLD")
    def test_source_lineage_mutation_is_blocked(self):
        def bad(_): return [{"code":"BAD","severity":"BLOCK","authorized_patch":{"path":"source_row_ids","before":["A"],"after":[],"authorization_ref":"BAD"}}]
        out = run_iterative_loop({"source_rows":[{"row_id":"A"}]},[("mutator",bad)],lambda _:[{"case_id":"R","status":"PASS"}])
        self.assertEqual(out.status,"BLOCKED")

if __name__ == "__main__": unittest.main()
