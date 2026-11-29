import json
import shutil
import tempfile
import unittest
from pathlib import Path

from v30core.validation.golden_dataset_audit import audit_golden_dataset, default_golden_root


class GoldenDatasetAuditTests(unittest.TestCase):
    def test_adjudicated_corpus_and_manifest_are_consistent(self):
        result = audit_golden_dataset()
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["source_count"], 4)
        self.assertEqual(result["case_count"], 1)
        self.assertEqual(result["auxiliary_regression_case_count"], 6)
        self.assertEqual(result["twisted_pair_regression_case_count"], 4)
        self.assertEqual(result["checked_cases"][0]["source_row_count"], 17)
        self.assertEqual(result["checked_cases"][0]["output_row_count"], 10)
        self.assertEqual(result["checked_cases"][0]["quantity_by_unit"], {"m": "11038"})

    def _copy_dataset(self):
        temp = tempfile.TemporaryDirectory()
        target = Path(temp.name) / "golden"
        shutil.copytree(default_golden_root(), target)
        self.addCleanup(temp.cleanup)
        return target

    def test_duplicate_source_id_blocks(self):
        root = self._copy_dataset()
        path = root / "sources" / "manifest.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["sources"].append(dict(doc["sources"][-1]))
        path.write_text(json.dumps(doc), encoding="utf-8")
        result = audit_golden_dataset(root)
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn("GOLDEN_SOURCE_ID_DUPLICATE",
                      {x["code"] for x in result["findings"]})

    def test_quantity_drift_blocks(self):
        root = self._copy_dataset()
        path = root / "cases" / "adjudicated" / "GOLD-IMG-20261128-001.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["labels"]["expected_standardized_rows"][0]["quantity"] = "54"
        path.write_text(json.dumps(doc), encoding="utf-8")
        result = audit_golden_dataset(root)
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn("GOLDEN_QUANTITY_TOTAL_MISMATCH",
                      {x["code"] for x in result["findings"]})

    def test_manifest_status_drift_blocks(self):
        root = self._copy_dataset()
        path = root / "sources" / "manifest.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        image = next(x for x in doc["sources"] if x.get("adjudicated_case_id"))
        image["adjudication_status"] = "NEEDS_CONTEXT"
        path.write_text(json.dumps(doc), encoding="utf-8")
        result = audit_golden_dataset(root)
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn("GOLDEN_MANIFEST_ADJUDICATION_DRIFT",
                      {x["code"] for x in result["findings"]})


if __name__ == "__main__":
    unittest.main()
