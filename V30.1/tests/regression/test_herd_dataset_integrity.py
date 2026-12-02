"""Integrity checks for the V30.1 Historical Error Regression Dataset (HERD)."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2] / "datasets" / "historical_errors"
MANIFEST = ROOT / "manifest.json"

class TestHERDDatasetIntegrity(unittest.TestCase):
    def load_jsonl(self, relative_path):
        path = ROOT / relative_path
        rows = []
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                self.fail(f"{path}:{line_no}: invalid JSONL: {exc}")
        return rows

    def test_manifest_counts_match_case_files(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        adjudicated = self.load_jsonl("cases/adjudicated/confirmed_model_rules.jsonl")
        defects = self.load_jsonl("cases/defect_observations/legacy_beta2_known_findings.jsonl")
        pending = self.load_jsonl("cases/pending_review/historical_candidates.jsonl")
        self.assertEqual(manifest["counts"]["adjudicated"], len(adjudicated))
        self.assertEqual(manifest["counts"]["defect_observations"], len(defects))
        self.assertEqual(manifest["counts"]["pending_review"], len(pending))
        self.assertEqual(manifest["counts"]["total"], len(adjudicated) + len(defects) + len(pending))

    def test_case_ids_are_unique_and_status_matches_directory(self):
        groups = [
            ("ADJUDICATED", self.load_jsonl("cases/adjudicated/confirmed_model_rules.jsonl")),
            ("DEFECT_OBSERVATION", self.load_jsonl("cases/defect_observations/legacy_beta2_known_findings.jsonl")),
            ("PENDING_REVIEW", self.load_jsonl("cases/pending_review/historical_candidates.jsonl")),
        ]
        ids = []
        for expected_status, cases in groups:
            for case in cases:
                ids.append(case["case_id"])
                self.assertEqual(case["status"], expected_status, case["case_id"])
        self.assertEqual(len(ids), len(set(ids)), "HERD case_id collision")

    def test_all_cases_have_traceable_minimum_evidence_and_scope(self):
        for rel in [
            "cases/adjudicated/confirmed_model_rules.jsonl",
            "cases/defect_observations/legacy_beta2_known_findings.jsonl",
            "cases/pending_review/historical_candidates.jsonl",
        ]:
            for case in self.load_jsonl(rel):
                self.assertTrue(case["raw_input"], case["case_id"])
                self.assertTrue(case["failure_mode"], case["case_id"])
                self.assertTrue(case["expected_behavior"], case["case_id"])
                self.assertTrue(case["evidence"]["source_ref"], case["case_id"])
                self.assertTrue(case["evidence"]["decision"], case["case_id"])
                self.assertTrue(case["scope"]["description"], case["case_id"])
                self.assertIn("blocking", case["execution"], case["case_id"])
                self.assertIn("test_layer", case["execution"], case["case_id"])

    def test_only_adjudicated_cases_are_blocking(self):
        for case in self.load_jsonl("cases/adjudicated/confirmed_model_rules.jsonl"):
            self.assertTrue(case["execution"]["blocking"], case["case_id"])
        for rel in [
            "cases/defect_observations/legacy_beta2_known_findings.jsonl",
            "cases/pending_review/historical_candidates.jsonl",
        ]:
            for case in self.load_jsonl(rel):
                self.assertFalse(case["execution"]["blocking"], case["case_id"])

    def test_no_raw_workbooks_are_in_herd_tree(self):
        forbidden = list(ROOT.rglob("*.xlsx")) + list(ROOT.rglob("*.xls")) + list(ROOT.rglob("*.pdf"))
        self.assertEqual(forbidden, [], "Raw source/customer files must remain outside the public repository.")

if __name__ == "__main__":
    unittest.main()
