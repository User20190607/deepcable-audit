import unittest
from decimal import Decimal
from v30core.pipeline import run_pipeline


class CurrentHandwrittenZCYJVBatchTests(unittest.TestCase):
    """End-to-end fixture for the newly confirmed handwritten ZC-YJV batch."""

    def test_confirmed_batch_full_v301_pipeline(self):
        source_id = "handwritten-zc-yjv-20261130-image-02"
        rows = [
            {"row_id":"HZ-001","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*120+2*70","quantity":"63","unit":"m",
             "quantity_evidence":{"components":["27","36"],"operator":"sum","stated_total":"63","unit":"m","source_type":"handwritten_calculation","source_ref":"image-row-1"},"quantity_evidence_required":True},
            {"row_id":"HZ-002","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*50+2*25","quantity":"64","unit":"m",
             "quantity_evidence":{"components":["36","28"],"operator":"sum","stated_total":"64","unit":"m","source_type":"handwritten_calculation_latest_not_crossed_out","source_ref":"image-row-2"},"quantity_evidence_required":True},
            {"row_id":"HZ-003","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*35+2*16","quantity":"34","unit":"m"},
            {"row_id":"HZ-004","source_id":source_id,"model":"ZC-YJV-0.6/1kV 4*50+1*25","quantity":"46","unit":"m"},
            {"row_id":"HZ-005","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*150+2*70","quantity":"96.5","unit":"m",
             "quantity_evidence":{"components":["51.5","12","33"],"operator":"sum","stated_total":"96.5","unit":"m","source_type":"handwritten_calculation","source_ref":"image-row-5"},"quantity_evidence_required":True},
            {"row_id":"HZ-006","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*95+2*50","quantity":"41","unit":"m"},
            {"row_id":"HZ-007","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*35+2*16","quantity":"76","unit":"m"},
            {"row_id":"HZ-008","source_id":source_id,"model":"ZC-YJV-0.6/1kV 4*16","quantity":"25","unit":"m"},
            {"row_id":"HZ-009","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*300+2*150","quantity":"158","unit":"m",
             "quantity_evidence":{"components":["52","54","52"],"operator":"sum","stated_total":"158","unit":"m","source_type":"user_confirmed_handwritten_calculation","source_ref":"image-row-9-user-confirmation"},"quantity_evidence_required":True},
            {"row_id":"HZ-010","source_id":source_id,"model":"ZC-YJV-0.6/1kV 3*240+2*120","quantity":"10","unit":"m"},
        ]
        role_overrides = [
            {"source_model":r["model"],"roles":["N","PE"],
             "authorization_ref":"user-confirmed: two additional cores are separately N and PE"}
            for r in rows if "+2*" in r["model"]
        ]
        result = run_pipeline({
            "batch_id":"ZC-YJV-HANDWRITTEN-20261130-02",
            "rows":rows,
            "auxiliary_role_overrides":role_overrides,
        })

        self.assertEqual(result["release_gate"]["status"], "RELEASED",
                         result["validation"]["findings"])
        self.assertEqual(result["iterative_loop"]["release_status"], "RELEASED")
        self.assertGreaterEqual(result["iterative_loop"]["iteration_count"], 1)
        self.assertEqual(result["validation"]["rule_registry_alignment"]["status"], "PASS")
        self.assertEqual(result["validation"]["golden_dataset_audit"]["status"], "PASS")
        self.assertEqual(result["validation"]["quantity_evidence_findings"], [])
        self.assertEqual(result["validation"]["quantity_evidence_independent_findings"], [])
        self.assertEqual(result["validation"]["model_quantity_separation_findings"], [])
        self.assertEqual(result["validation"]["reverse_audit"]["status"], "PASS")

        by_model = {r["model"]:r for r in result["aggregated_rows"]}
        expected = {
            "ZC-YJV-0.6/1kV 3×300+2×150":"158",
            "ZC-YJV-0.6/1kV 3×240+2×120":"10",
            "ZC-YJV-0.6/1kV 3×150+2×70":"96.5",
            "ZC-YJV-0.6/1kV 3×120+2×70":"63",
            "ZC-YJV-0.6/1kV 3×95+2×50":"41",
            "ZC-YJV-0.6/1kV 4×50+1×25":"46",
            "ZC-YJV-0.6/1kV 3×50+2×25":"64",
            "ZC-YJV-0.6/1kV 3×35+2×16":"110",
            "ZC-YJV-0.6/1kV 4×16":"25",
        }
        self.assertEqual({k:v["quantity"] for k,v in by_model.items()}, expected)
        total = sum((Decimal(v["quantity"]) for v in result["aggregated_rows"]), Decimal("0"))
        self.assertEqual(total, Decimal("613.5"))
        combined = by_model["ZC-YJV-0.6/1kV 3×35+2×16"]
        self.assertEqual([x["row_id"] for x in combined["source_rows"]], ["HZ-003","HZ-007"])
        self.assertEqual(
            [x["quantity_evidence"]["components"] for x in by_model["ZC-YJV-0.6/1kV 3×300+2×150"]["source_rows"]],
            [["52","54","52"]],
        )
        self.assertIsNotNone(result["tsv5"])


if __name__ == "__main__":
    unittest.main()
