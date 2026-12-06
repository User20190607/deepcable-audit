import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.v31.rule_freeze import (
    RuleFreezeError,
    append_decision,
    freeze_batch,
    read_decision_log,
    verify_freeze,
)


class RuleFreezeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "rules").mkdir()
        (self.root / "rules" / "rules.json").write_text('{"ruleset":"r1"}', encoding="utf-8")
        self.source = self.root / "source.tsv"
        self.source.write_text("model\tunit\tqty\nZC-YJV-5×16\tm\t10\n", encoding="utf-8")
        self.preflight_config = self.root / "preflight.json"
        self.preflight_config.write_text('{"schema_version":"1.0.0"}', encoding="utf-8")
        self.preflight_evidence = self.root / "preflight_evidence.json"
        self.preflight_evidence.write_text('{"check_id":"ENV-001","status":"PASS"}', encoding="utf-8")
        self.log = self.root / "decision_log.json"
        self.freeze = self.root / "freeze.json"
        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "v31-test@example.invalid"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "V31 Test"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "rules/rules.json", "preflight.json"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-m", "fixture baseline"], cwd=self.root, check=True, capture_output=True)

    def tearDown(self):
        self.temp.cleanup()

    def add_decision(self, status="CONFIRMED"):
        return append_decision(
            self.log,
            batch_id="batch-001",
            topic="model_normalization",
            decision="Apply explicitly approved normalization rules",
            scope="This batch only",
            decision_status=status,
            authorization_source="Explicit user decision",
            actor="authorized_user",
            effective_ruleset_version="ruleset-1.0",
        )

    def test_append_only_hash_chain(self):
        first = self.add_decision()
        second = self.add_decision("PENDING")
        log = read_decision_log(self.log)
        self.assertEqual(len(log["events"]), 2)
        self.assertEqual(second["previous_event_hash"], first["event_hash"])

    def test_tampered_event_is_rejected(self):
        self.add_decision()
        data = json.loads(self.log.read_text(encoding="utf-8"))
        data["events"][0]["decision"] = "silently changed"
        self.log.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(RuleFreezeError, "CHAIN_BROKEN"):
            read_decision_log(self.log)

    def test_freeze_hashes_real_source_and_rule_bytes(self):
        self.add_decision()
        result = freeze_batch(
            repo_root=self.root,
            batch_id="batch-001",
            source_path=self.source,
            rule_artifacts=[{"role": "ruleset", "path": "rules/rules.json"}],
            preflight_config_path=self.preflight_config,
            preflight_evidence_path=self.preflight_evidence,
            decision_log_path=self.log,
            freeze_output_path=self.freeze,
        )
        verified = verify_freeze(self.freeze)
        self.assertEqual(verified["status"], "PASS")
        self.assertTrue(verified["downstream_release_eligible"])

    def test_pending_decision_freezes_but_blocks_release_eligibility(self):
        self.add_decision()
        self.add_decision("HOLD")
        result = freeze_batch(
            repo_root=self.root,
            batch_id="batch-001",
            source_path=self.source,
            rule_artifacts=[{"role": "ruleset", "path": "rules/rules.json"}],
            preflight_config_path=self.preflight_config,
            preflight_evidence_path=self.preflight_evidence,
            decision_log_path=self.log,
            freeze_output_path=self.freeze,
        )
        self.assertFalse(result["downstream_release_eligible"])

    def test_freeze_cannot_be_overwritten(self):
        self.add_decision()
        kwargs = dict(
            repo_root=self.root,
            batch_id="batch-001",
            source_path=self.source,
            rule_artifacts=[{"role": "ruleset", "path": "rules/rules.json"}],
            preflight_config_path=self.preflight_config,
            preflight_evidence_path=self.preflight_evidence,
            decision_log_path=self.log,
            freeze_output_path=self.freeze,
        )
        freeze_batch(**kwargs)
        with self.assertRaisesRegex(RuleFreezeError, "IMMUTABLE_ARTIFACT_EXISTS"):
            freeze_batch(**kwargs)

    def test_rule_artifact_change_after_freeze_is_detected(self):
        self.add_decision()
        freeze_batch(
            repo_root=self.root,
            batch_id="batch-001",
            source_path=self.source,
            rule_artifacts=[{"role": "ruleset", "path": "rules/rules.json"}],
            preflight_config_path=self.preflight_config,
            preflight_evidence_path=self.preflight_evidence,
            decision_log_path=self.log,
            freeze_output_path=self.freeze,
        )
        (self.root / "rules" / "rules.json").write_text('{"ruleset":"tampered"}', encoding="utf-8")
        with self.assertRaisesRegex(RuleFreezeError, "RULE_ARTIFACT_CHANGED"):
            verify_freeze(self.freeze)

    def test_preflight_config_change_after_freeze_is_detected(self):
        self.add_decision()
        freeze_batch(
            repo_root=self.root,
            batch_id="batch-001",
            source_path=self.source,
            rule_artifacts=[{"role": "ruleset", "path": "rules/rules.json"}],
            preflight_config_path=self.preflight_config,
            preflight_evidence_path=self.preflight_evidence,
            decision_log_path=self.log,
            freeze_output_path=self.freeze,
        )
        self.preflight_config.write_text('{"schema_version":"tampered"}', encoding="utf-8")
        with self.assertRaisesRegex(RuleFreezeError, "PREFLIGHT_CONFIG_CHANGED"):
            verify_freeze(self.freeze)

    def test_source_change_after_freeze_is_detected(self):
        self.add_decision()
        freeze_batch(
            repo_root=self.root,
            batch_id="batch-001",
            source_path=self.source,
            rule_artifacts=[{"role": "ruleset", "path": "rules/rules.json"}],
            preflight_config_path=self.preflight_config,
            preflight_evidence_path=self.preflight_evidence,
            decision_log_path=self.log,
            freeze_output_path=self.freeze,
        )
        self.source.write_text("tampered", encoding="utf-8")
        with self.assertRaisesRegex(RuleFreezeError, "SOURCE_CHANGED"):
            verify_freeze(self.freeze)


if __name__ == "__main__":
    unittest.main()
