import unittest
from v30core.validation.transformation_separation_validator import validate_model_quantity_separation


class TransformationSeparationValidatorTests(unittest.TestCase):
    def _fixture(self):
        model_audit = {"applied": True, "rule_id": "CABLE-TWISTED-4CORE-MODEL-001",
                       "family": "RYS", "section": "1.5", "source_structure": "4×1.5",
                       "normalized_structure": "2×1.5"}
        quantity_audit = {"applied": True, "rule_id": "CABLE-TWISTED-4CORE-QUANTITY-002",
                          "factor": "2", "before": "12085.15", "after": "24170.30"}
        row = {"row_id": "R1", "model_rule_audit": model_audit,
               "quantity_rule_audit": quantity_audit}
        link = {"row_id": "R1", "normalized_model": "WDZBN-RYS-B1-300/300V 2×1.5",
                "quantity_after_conversion": "24170.30",
                "model_rule_audit": model_audit, "quantity_rule_audit": quantity_audit}
        group = {"model": link["normalized_model"], "source_rows": [link]}
        return [row], [group]

    def test_separate_audits_and_lineage_pass(self):
        source, groups = self._fixture()
        self.assertEqual(validate_model_quantity_separation(source, groups), [])

    def test_model_audit_must_not_contain_quantity_fields(self):
        source, groups = self._fixture()
        source[0]["model_rule_audit"]["factor"] = "2"
        self.assertIn("MODEL_RULE_MUTATES_QUANTITY_FIELD",
                      {x["code"] for x in validate_model_quantity_separation(source, groups)})

    def test_quantity_audit_must_not_contain_model_fields(self):
        source, groups = self._fixture()
        source[0]["quantity_rule_audit"]["normalized_model"] = "2×2×1.5"
        self.assertIn("QUANTITY_RULE_MUTATES_MODEL_FIELD",
                      {x["code"] for x in validate_model_quantity_separation(source, groups)})

    def test_quantity_must_match_decimal_factor(self):
        source, groups = self._fixture()
        source[0]["quantity_rule_audit"]["after"] = "12085.15"
        self.assertIn("QUANTITY_TRANSFORM_ARITHMETIC_INVALID",
                      {x["code"] for x in validate_model_quantity_separation(source, groups)})

    def test_missing_or_duplicate_source_link_blocks(self):
        source, groups = self._fixture()
        groups[0]["source_rows"].append(groups[0]["source_rows"][0])
        self.assertIn("MODEL_QUANTITY_SOURCE_LINEAGE_INVALID",
                      {x["code"] for x in validate_model_quantity_separation(source, groups)})


if __name__ == "__main__":
    unittest.main()
