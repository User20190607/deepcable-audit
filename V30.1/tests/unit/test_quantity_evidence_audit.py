import unittest
from v30core.validation.quantity_evidence_validator import validate_quantity_evidence
from v30core.validation.quantity_evidence_independent_validator import audit_quantity_evidence_independently


class QuantityEvidenceAuditTests(unittest.TestCase):
    def _fixture(self, components=None, stated="64", source="64", required=True):
        proof = {"components": components or ["36", "28"], "operator": "sum",
                 "stated_total": stated, "unit": "m", "source_type": "handwritten_calculation",
                 "source_ref": "image-row-2"}
        row = {"row_id": "Q2", "original_quantity": source, "original_unit": "m",
               "quantity_evidence": proof, "quantity_evidence_required": required}
        link = {"row_id": "Q2", "quantity_evidence": {"components": list(proof["components"]), **{k:v for k,v in proof.items() if k != "components"}}}
        return [row], [{"model": "ZC-YJV-0.6/1kV 3×50+2×25", "source_rows": [link]}]

    def test_36_plus_28_equals_64_passes_both_validators(self):
        rows, groups = self._fixture()
        self.assertEqual(validate_quantity_evidence(rows, groups), [])
        self.assertEqual(audit_quantity_evidence_independently(rows, groups), [])

    def test_component_sum_mismatch_blocks(self):
        rows, groups = self._fixture(components=["36", "27"])
        self.assertIn("QUANTITY_EVIDENCE_SUM_MISMATCH",
                      {x["code"] for x in validate_quantity_evidence(rows, groups)})
        self.assertIn("INDEPENDENT_QUANTITY_EVIDENCE_SUM_MISMATCH",
                      {x["code"] for x in audit_quantity_evidence_independently(rows, groups)})

    def test_evidence_total_must_match_source_quantity(self):
        rows, groups = self._fixture(source="63")
        self.assertIn("QUANTITY_EVIDENCE_SOURCE_QUANTITY_MISMATCH",
                      {x["code"] for x in validate_quantity_evidence(rows, groups)})

    def test_required_evidence_cannot_be_missing(self):
        rows, groups = self._fixture()
        rows[0]["quantity_evidence"] = None
        self.assertIn("QUANTITY_EVIDENCE_MISSING",
                      {x["code"] for x in validate_quantity_evidence(rows, groups)})
        self.assertIn("INDEPENDENT_QUANTITY_EVIDENCE_MISSING",
                      {x["code"] for x in audit_quantity_evidence_independently(rows, groups)})

    def test_decimal_components_are_exact(self):
        rows, groups = self._fixture(components=["36.125", "27.875"], stated="64", source="64")
        self.assertEqual(validate_quantity_evidence(rows, groups), [])
        self.assertEqual(audit_quantity_evidence_independently(rows, groups), [])

    def test_source_lineage_must_preserve_evidence(self):
        rows, groups = self._fixture()
        groups[0]["source_rows"][0]["quantity_evidence"]["components"] = ["36", "27"]
        self.assertIn("QUANTITY_EVIDENCE_LINEAGE_INVALID",
                      {x["code"] for x in validate_quantity_evidence(rows, groups)})
        self.assertIn("INDEPENDENT_QUANTITY_EVIDENCE_LINEAGE_INVALID",
                      {x["code"] for x in audit_quantity_evidence_independently(rows, groups)})


if __name__ == "__main__":
    unittest.main()
