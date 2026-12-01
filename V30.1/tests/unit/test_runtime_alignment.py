import json
import tempfile
import unittest
from pathlib import Path

from v30core.validation.runtime_alignment import audit_runtime_alignment, default_registry_path


class RuntimeAlignmentTests(unittest.TestCase):
    def test_canonical_registry_covers_all_runtime_rules(self):
        result = audit_runtime_alignment()
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["runtime_rule_count"], 46)
        self.assertEqual(result["registered_rule_count"], 46)
        self.assertEqual(result["test_reference_count"], 78)
        self.assertEqual(result["missing_test_references"], [])
        self.assertEqual(result["missing_runtime_rules"], [])
        self.assertEqual(result["orphaned_active_rules"], [])
        self.assertEqual(result["inactive_runtime_rules"], [])

    def _audit_mutated(self, mutate):
        document = json.loads(default_registry_path().read_text(encoding="utf-8"))
        mutate(document)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "registry.json"
            path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
            return audit_runtime_alignment(path)

    def test_missing_runtime_rule_blocks(self):
        result = self._audit_mutated(
            lambda doc: doc["rules"].pop(next(i for i, r in enumerate(doc["rules"])
                                                if r["rule_id"] == "PREFIX-WDZ-RYY"))
        )
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn("RUNTIME_RULE_NOT_REGISTERED",
                      {x["code"] for x in result["errors"]})

    def test_orphan_active_rule_blocks(self):
        def add_orphan(doc):
            orphan = dict(doc["rules"][0])
            orphan["rule_id"] = "ORPHAN-RULE"
            orphan["name"] = "Orphan rule"
            orphan["condition"] = {"family": "NOT-IN-RUNTIME"}
            orphan["tests"] = ["test_runtime_alignment.py::test_orphan_active_rule_blocks"]
            doc["rules"].append(orphan)
        result = self._audit_mutated(add_orphan)
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn("ACTIVE_REGISTRY_RULE_NOT_EXECUTED",
                      {x["code"] for x in result["errors"]})

    def test_unresolved_test_reference_blocks(self):
        def break_test_ref(doc):
            doc["rules"][0]["tests"] = ["test_voltage_matrix.py::test_does_not_exist"]
        result = self._audit_mutated(break_test_ref)
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn("RULE_TEST_REFERENCE_UNRESOLVED",
                      {x["code"] for x in result["errors"]})

    def test_missing_test_mapping_blocks(self):
        def remove_tests(doc):
            next(r for r in doc["rules"] if r["rule_id"] == "VOLT-RVV-300-500")["tests"] = []
        result = self._audit_mutated(remove_tests)
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn("RULE_TEST_MAPPING_MISSING",
                      {x["code"] for x in result["errors"]})


if __name__ == "__main__":
    unittest.main()
