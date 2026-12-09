import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from tools.v31.preflight import (
    BaselineTestEvidence,
    PreflightConfig,
    run_preflight,
    write_evidence,
)


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob_sha(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "inputs").mkdir(parents=True)
        (self.root / "tools").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "rules").mkdir()
        (self.root / "V30.1" / "v30core" / "rules").mkdir(parents=True)
        (self.root / "registries" / "v31").mkdir(parents=True)

        self.source = self.root / "inputs" / "中文清单.tsv"
        self.source.write_text("型号\t单位\t数量\nWDZ-BYJ 3x4\tm\t1\n", encoding="utf-8", newline="\n")
        self.rule = self.root / "rules" / "rule.json"
        self.rule.write_text(
            json.dumps({"registry_version": "1.1.1", "rules": []}, ensure_ascii=False),
            encoding="utf-8",
        )
        self.script = self.root / "tools" / "sample.py"
        self.script.write_text("VALUE = '正常'\n", encoding="utf-8")
        self.test_file = self.root / "tests" / "test_sample.py"
        self.test_file.write_text(
            "import unittest\n\nclass SampleTest(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n",
            encoding="utf-8",
        )
        self._write_inherited_registries()

    def tearDown(self):
        self.temp.cleanup()

    def _write_inherited_registries(self):
        entries = []
        fixtures = [
            (
                "Conductor Nominal Size Registry",
                "CONDUCTOR-NOMINAL-SIZE-REGISTRY",
                "conductor_nominal_size_registry.json",
                {"registry_id": "CONDUCTOR-NOMINAL-SIZE-REGISTRY", "version": "1.0.0", "status": "provisional", "values_mm2": ["25", "50"]},
            ),
            (
                "Auxiliary Core Sizing Registry",
                "AUXILIARY-CORE-SIZING-REGISTRY",
                "auxiliary_core_sizing_registry.json",
                {"registry_id": "AUXILIARY-CORE-SIZING-REGISTRY", "version": "1.0.0", "status": "user_reference", "structures": [], "entries": []},
            ),
        ]
        runtime_entries = []
        for name, registry_id, filename, data in fixtures:
            raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            relative = f"V30.1/v30core/rules/{filename}"
            (self.root / relative).write_bytes(raw)
            blob = git_blob_sha(raw)
            entries.append({
                "registry_name": name,
                "registry_id": registry_id,
                "source_ref": "V30.1",
                "source_path": relative,
                "registry_version": "1.0.0",
                "expected_git_blob_sha": blob,
            })
            runtime_entries.append({
                "registry_name": name, "registry_id": registry_id,
                "source_version": "V30.1", "source_path": relative,
                "version_field": "version", "registry_version": "1.0.0",
                "expected_status": data["status"], "expected_git_blob_sha": blob,
            })

        native = [
            ("Combustion Prefix Mapping Registry", "COMBUSTION_PREFIX_MAPPING_REGISTRY", "combustion_prefix_mapping_registry.v1.json", "1.1.1", "ACTIVE_USER_AUTHORIZED_RULESET"),
            ("Flexible Cable Type Designation Registry", "FLEXIBLE_CABLE_TYPE_DESIGNATION_REGISTRY", "flexible_cable_type_designation_registry.v0.1.0.json", "0.1.0", "SOURCE_TRANSCRIPTION_DRAFT_NOT_STANDARD_VERIFIED"),
            ("Low Smoke Product Family Registry", "LOW_SMOKE_PRODUCT_FAMILY_REGISTRY", "low_smoke_product_family_registry.v1.json", "1.0.0", "CANDIDATE_REGISTRY_NOT_PRODUCTION_ENABLED"),
            ("Product Identity Master Registry", "PRODUCT_IDENTITY_MASTER_REGISTRY", "product_identity_master_registry.v0.1.0.json", "0.1.0", "DRAFT_CANDIDATE_NOT_PRODUCTION_ENABLED"),
            ("Voltage Profile Registry", "V31_VOLTAGE_PROFILE_REGISTRY", "voltage_profile_registry.v1.json", "1.0.0", "ACTIVE_INHERITED_RULES_PINNED"),
        ]
        for name, registry_id, filename, version, status in native:
            relative = f"registries/v31/{filename}"
            data = {"registry_id": registry_id, "registry_version": version, "status": status}
            raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            (self.root / relative).write_bytes(raw)
            runtime_entries.append({
                "registry_name": name, "registry_id": registry_id,
                "source_version": "V31", "source_path": relative,
                "version_field": "registry_version", "registry_version": version,
                "expected_status": status, "expected_git_blob_sha": git_blob_sha(raw),
            })

        manifest = {
            "manifest_id": "TEST",
            "manifest_version": "1.0.0",
            "status": "ACTIVE",
            "registries": entries,
        }
        self.registry_manifest = self.root / "registries" / "v31" / "inherited_registry_manifest.v1.json"
        self.registry_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

        runtime_manifest = {
            "manifest_id": "V31_CURRENT_RUNTIME_RULE_MANIFEST",
            "manifest_version": "1.0.0",
            "engine_version": "31.0.0",
            "status": "ACTIVE",
            "registries": runtime_entries,
        }
        (self.root / "registries" / "v31" / "runtime_manifest.v1.json").write_text(
            json.dumps(runtime_manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def source_sha(self):
        return sha256(self.source.read_bytes())

    def rule_sha(self):
        return sha256(self.rule.read_bytes())

    def registry_manifest_sha(self):
        return sha256(self.registry_manifest.read_bytes())

    def config_mapping(self, **overrides):
        mapping = {
            "schema_version": "1.0.0",
            "python": {"major": sys.version_info.major, "minor": sys.version_info.minor},
            "dependencies": ["openpyxl", "pytest"],
            "syntax_targets": ["tools", "tests"],
            "test_entry": "tests",
            "source_artifacts": [{
                "path": "inputs/中文清单.tsv",
                "expected_sha256": self.source_sha(),
                "utf8": True,
            }],
            "rule_artifacts": [{
                "path": "rules/rule.json",
                "expected_sha256": self.rule_sha(),
                "expected_version": "1.1.1",
                "version_field": "registry_version",
            }],
            "registry_manifests": [{
                "path": "registries/v31/inherited_registry_manifest.v1.json",
                "expected_sha256": self.registry_manifest_sha(),
                "expected_version": "1.0.0",
                "version_field": "manifest_version",
            }],
            "output_dir": "outputs/run",
            "evidence_path": "outputs/run/preflight_evidence.json",
        }
        mapping.update(overrides)
        return mapping

    def make_config(self, **overrides):
        return PreflightConfig.from_mapping(self.config_mapping(**overrides))

    def assert_no_downstream(self):
        for name in ("gate.json", "signoff.json", "manifest.json", "final.xlsx", "audit.json"):
            self.assertFalse((self.root / "outputs" / "run" / name).exists())

    def test_success_records_complete_evidence(self):
        result = run_preflight(self.make_config(), self.root)
        self.assertEqual(result.status, "PASS")
        self.assertFalse(result.stopped_early)
        self.assertEqual(result.to_dict()["checks"][0]["check_id"], "ENV-001")
        step_ids = [step.step_id for step in result.steps]
        self.assertIn("V31-RULE-ASSET-LOCK", step_ids)
        self.assertIn("SCRIPTS-SYNTAX", step_ids)
        self.assertIn("OUTPUT-WRITABLE", step_ids)
        self.assertEqual(len(result.input_fingerprint), 64)
        evidence = write_evidence(result, self.root / "outputs" / "evidence.json")
        document = json.loads(evidence.read_text(encoding="utf-8"))
        self.assertEqual(document["status"], "PASS")
        self.assertIn("steps", document)
        self.assert_no_downstream()

    def test_missing_v31_native_registry_blocks_before_output(self):
        (self.root / "registries" / "v31" / "product_identity_master_registry.v0.1.0.json").unlink()
        result = run_preflight(self.make_config(), self.root)
        self.assertEqual(result.status, "BLOCK")
        self.assertEqual(result.failure_items[0]["code"], "V31_RULE_ASSET_LOCK_FAILED")
        self.assertTrue(result.stopped_early)
        self.assertFalse((self.root / "outputs" / "run").exists())

    def test_hash_mismatch_fails_fast_before_output(self):
        mapping = self.config_mapping()
        mapping["source_artifacts"][0]["expected_sha256"] = "0" * 64
        result = run_preflight(PreflightConfig.from_mapping(mapping), self.root)
        self.assertEqual(result.status, "BLOCK")
        self.assertTrue(result.stopped_early)
        self.assertEqual(result.failure_items[0]["code"], "HASH_MISMATCH")
        self.assertFalse((self.root / "outputs" / "run").exists())
        self.assert_no_downstream()

    def test_invalid_utf8_source_blocks(self):
        raw = b"\xff\xfe\x00\x00"
        self.source.write_bytes(raw)
        mapping = self.config_mapping()
        mapping["source_artifacts"][0]["expected_sha256"] = sha256(raw)
        result = run_preflight(PreflightConfig.from_mapping(mapping), self.root)
        self.assertEqual(result.status, "BLOCK")
        self.assertEqual(result.failure_items[0]["code"], "INVALID_UTF8")
        self.assertTrue(result.stopped_early)
        self.assert_no_downstream()

    def test_syntax_error_stops_before_output_creation(self):
        (self.root / "tools" / "bad.py").write_text("def broken(:\n", encoding="utf-8")
        result = run_preflight(self.make_config(), self.root)
        self.assertEqual(result.status, "BLOCK")
        self.assertEqual(result.failure_items[0]["code"], "PYTHON_SYNTAX_ERROR")
        self.assertEqual(result.steps[-1].step_id, "SCRIPTS-SYNTAX")
        self.assertFalse((self.root / "outputs" / "run").exists())
        self.assert_no_downstream()

    def test_invalid_output_directory_blocks(self):
        (self.root / "blocked-output").write_text("file, not directory", encoding="utf-8")
        result = run_preflight(self.make_config(output_dir="blocked-output"), self.root)
        self.assertEqual(result.status, "BLOCK")
        self.assertEqual(result.failure_items[0]["code"], "OUTPUT_NOT_WRITABLE")
        self.assertEqual(result.steps[-1].step_id, "OUTPUT-WRITABLE")
        self.assert_no_downstream()

    def test_test_entry_missing_blocks_before_output(self):
        (self.root / "tests" / "test_sample.py").unlink()
        result = run_preflight(self.make_config(), self.root)
        self.assertEqual(result.status, "BLOCK")
        self.assertEqual(result.failure_items[0]["code"], "TEST_ENTRY_MISSING")
        self.assertFalse((self.root / "outputs" / "run").exists())
        self.assert_no_downstream()

    @unittest.skipUnless(os.name == "nt", "Windows exclusive-lock behavior")
    def test_locked_excel_blocks(self):
        import msvcrt

        excel = self.root / "inputs" / "占用.xlsx"
        excel.write_bytes(b"PK\x03\x04fake-xlsx\n")
        mapping = self.config_mapping()
        mapping["excel_artifacts"] = [{
            "path": "inputs/占用.xlsx",
            "expected_sha256": sha256(excel.read_bytes()),
        }]
        fd = os.open(excel, os.O_RDWR | getattr(os, "O_BINARY", 0))
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            result = run_preflight(PreflightConfig.from_mapping(mapping), self.root)
        finally:
            try:
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            finally:
                os.close(fd)
        self.assertEqual(result.status, "BLOCK")
        self.assertEqual(result.failure_items[0]["code"], "EXCEL_LOCKED_OR_UNAVAILABLE")
        self.assertTrue((self.root / "outputs" / "run").is_dir())
        self.assert_no_downstream()

    def test_recorded_baseline_failure_is_warn_not_new_failure(self):
        command = [sys.executable, "-c", "import sys; sys.stdout.write('known'); sys.exit(1)"]
        baseline = BaselineTestEvidence(
            exit_code=1,
            stdout_sha256=sha256(b"known"),
            stderr_sha256=sha256(b""),
        )
        mapping = self.config_mapping(test_command=command)
        mapping["baseline_test"] = {
            "exit_code": baseline.exit_code,
            "stdout_sha256": baseline.stdout_sha256,
            "stderr_sha256": baseline.stderr_sha256,
        }
        result = run_preflight(PreflightConfig.from_mapping(mapping), self.root)
        self.assertEqual(result.status, "WARN")
        self.assertFalse(result.stopped_early)
        test_step = next(step for step in result.steps if step.step_id == "TESTS-EXECUTION")
        self.assertEqual(test_step.data["failure_origin"], "PREEXISTING_BASELINE")


if __name__ == "__main__":
    unittest.main()