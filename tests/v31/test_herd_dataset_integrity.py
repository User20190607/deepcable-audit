"""V31 HERD corpus integrity and evidence-class separation tests.

These tests validate the migrated dataset only. They do not execute case
expectations against the V31 runtime; that requires a separately reviewed
runtime adapter and rule-authorization mapping.
"""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2] / "datasets" / "v31" / "herd"
MANIFEST_PATH = ROOT / "manifest.json"
SCHEMA_PATH = ROOT / "schema" / "case.schema.json"
STATUS_FILES = (
    ("ADJUDICATED", "cases/adjudicated/confirmed_model_rules.jsonl"),
    ("DEFECT_OBSERVATION", "cases/defect_observations/legacy_beta2_known_findings.jsonl"),
    ("PENDING_REVIEW", "cases/pending_review/historical_candidates.jsonl"),
)
ALLOWED_SCOPE_TYPES = {
    "GLOBAL_USER_AUTHORIZATION",
    "PROJECT_BOUND",
    "PRODUCT_STANDARD_PARSE_ONLY",
    "BATCH_BOUND",
    "UNRESOLVED",
}
ALLOWED_TEST_LAYERS = {
    "M1", "M2", "M3", "RULE_ENGINE", "PIPELINE", "OUTPUT",
    "BASELINE_ONLY", "NONE",
}


def git_blob_sha(path):
    data = path.read_bytes()
    header = b"blob " + str(len(data)).encode("ascii") + b"\\0"
    return hashlib.sha1(header + data).hexdigest()


class TestV31HERDIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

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

    def all_groups(self):
        return [
            (status, relative_path, self.load_jsonl(relative_path))
            for status, relative_path in STATUS_FILES
        ]

    def test_manifest_counts_match_case_files(self):
        groups = self.all_groups()
        counts = {status: len(rows) for status, _, rows in groups}
        self.assertEqual(self.manifest["counts"]["adjudicated"], counts["ADJUDICATED"])
        self.assertEqual(self.manifest["counts"]["defect_observations"], counts["DEFECT_OBSERVATION"])
        self.assertEqual(self.manifest["counts"]["pending_review"], counts["PENDING_REVIEW"])
        self.assertEqual(self.manifest["counts"]["total"], sum(counts.values()))
        self.assertEqual(counts, {
            "ADJUDICATED": 16,
            "DEFECT_OBSERVATION": 5,
            "PENDING_REVIEW": 3,
        })

    def test_case_ids_are_unique_and_status_matches_directory(self):
        ids = []
        for expected_status, _, cases in self.all_groups():
            for case in cases:
                ids.append(case["case_id"])
                self.assertEqual(case["status"], expected_status, case["case_id"])
                self.assertRegex(case["case_id"], r"^HERD-[A-Z0-9]+-[0-9]{4}$")
        self.assertEqual(len(ids), len(set(ids)), "HERD case_id collision")

    def test_cases_satisfy_required_schema_contract(self):
        required = set(self.schema["required"])
        allowed = set(self.schema["properties"])
        for _, relative_path, cases in self.all_groups():
            for case in cases:
                self.assertTrue(required.issubset(case), case.get("case_id"))
                self.assertTrue(set(case).issubset(allowed), case["case_id"])
                self.assertIn(case["status"], self.schema["properties"]["status"]["enum"])
                self.assertIn(case["scope"]["type"], ALLOWED_SCOPE_TYPES, case["case_id"])
                self.assertIn(case["execution"]["test_layer"], ALLOWED_TEST_LAYERS, case["case_id"])
                self.assertIsInstance(case["raw_input"], dict, case["case_id"])
                self.assertIsInstance(case["expected_behavior"], dict, case["case_id"])
                self.assertTrue(case["failure_mode"], case["case_id"])
                self.assertTrue(case["evidence"]["source_ref"], case["case_id"])
                self.assertTrue(case["evidence"]["decision"], case["case_id"])
                self.assertTrue(case["scope"]["description"], case["case_id"])
                self.assertIsInstance(case["execution"]["blocking"], bool, case["case_id"])
                self.assertIn("cases/", relative_path)

    def test_only_adjudicated_cases_are_blocking(self):
        for status, _, cases in self.all_groups():
            for case in cases:
                self.assertEqual(
                    case["execution"]["blocking"],
                    status == "ADJUDICATED",
                    case["case_id"],
                )

    def test_case_files_match_pinned_source_git_blobs(self):
        expected = self.manifest["source_lineage"]["copied_case_asset_git_blob_sha"]
        for relative_path, expected_sha in expected.items():
            with self.subTest(path=relative_path):
                self.assertEqual(git_blob_sha(ROOT / relative_path), expected_sha)

    def test_semantic_runtime_execution_is_explicitly_not_wired(self):
        self.assertEqual(
            self.manifest["execution"]["semantic_runtime_execution"],
            "NOT_YET_WIRED",
        )
        self.assertEqual(self.manifest["execution"]["integrity_test"], "blocking")

    def test_no_raw_customer_source_files_are_in_herd_tree(self):
        forbidden_suffixes = {".xlsx", ".xls", ".pdf", ".zip", ".png", ".jpg", ".jpeg"}
        forbidden = [
            path for path in ROOT.rglob("*")
            if path.is_file() and path.suffix.lower() in forbidden_suffixes
        ]
        self.assertEqual(forbidden, [], "Raw source/customer files must remain outside the public repository.")


if __name__ == "__main__":
    unittest.main()
