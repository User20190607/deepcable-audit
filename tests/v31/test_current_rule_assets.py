import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.v31.current_rule_assets import (
    RuntimeManifestError,
    load_current_rule_assets,
)


class CurrentRuleAssetsTests(unittest.TestCase):
    def make_repo(self, tamper=False, omit=None, version="31.0.0"):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        entries = []
        specs = [
            ("Combustion Prefix Mapping Registry", "COMBUSTION_PREFIX_MAPPING_REGISTRY", "registries/v31/a.json", "registry_version", "1.1.1", "ACTIVE_USER_AUTHORIZED_RULESET", "V31"),
            ("Flexible Cable Type Designation Registry", "FLEXIBLE_CABLE_TYPE_DESIGNATION_REGISTRY", "registries/v31/b.json", "registry_version", "0.1.0", "SOURCE_TRANSCRIPTION_DRAFT_NOT_STANDARD_VERIFIED", "V31"),
            ("Low Smoke Product Family Registry", "LOW_SMOKE_PRODUCT_FAMILY_REGISTRY", "registries/v31/c.json", "registry_version", "1.0.0", "CANDIDATE_REGISTRY_NOT_PRODUCTION_ENABLED", "V31"),
            ("Product Identity Master Registry", "PRODUCT_IDENTITY_MASTER_REGISTRY", "registries/v31/d.json", "registry_version", "0.1.0", "DRAFT_CANDIDATE_NOT_PRODUCTION_ENABLED", "V31"),
            ("Conductor Nominal Size Registry", "CONDUCTOR-NOMINAL-SIZE-REGISTRY", "V30.1/a.json", "version", "1.0.0", "ACTIVE", "V30.1"),
            ("Auxiliary Core Sizing Registry", "AUXILIARY-CORE-SIZING-REGISTRY", "V30.1/b.json", "version", "1.0.0", "ACTIVE", "V30.1"),
        ]
        for name, rid, rel, vf, ver, status, source in specs:
            if name == omit:
                continue
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            data = {"registry_id": rid, vf: ver, "status": status}
            raw = (json.dumps(data, separators=(",", ":")) + "\n").encode()
            path.write_bytes(raw)
            sha = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
            if tamper and name == "Combustion Prefix Mapping Registry":
                sha = "0" * 40
            entries.append({
                "registry_name": name, "registry_id": rid, "source_path": rel,
                "version_field": vf, "registry_version": ver,
                "expected_status": status, "expected_git_blob_sha": sha,
                "source_version": source,
            })
        manifest = {
            "manifest_id": "V31_CURRENT_RUNTIME_RULE_MANIFEST",
            "manifest_version": "1.0.0", "engine_version": version,
            "status": "ACTIVE", "registries": entries,
        }
        mp = root / "registries/v31/runtime_manifest.v1.json"
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(json.dumps(manifest), encoding="utf-8")
        return temp, root

    def test_all_current_and_explicitly_inherited_assets_load(self):
        temp, root = self.make_repo()
        with temp:
            result = load_current_rule_assets(root)
            self.assertEqual(len(result["registries"]), 6)
            self.assertFalse(result["legacy_fallback_enabled"])
            self.assertFalse(result["registries"]["Low Smoke Product Family Registry"]["production_enabled"])

    def test_missing_asset_blocks(self):
        temp, root = self.make_repo(omit="Product Identity Master Registry")
        with temp, self.assertRaises(RuntimeManifestError):
            load_current_rule_assets(root)

    def test_hash_mismatch_blocks(self):
        temp, root = self.make_repo(tamper=True)
        with temp, self.assertRaises(RuntimeManifestError):
            load_current_rule_assets(root)

    def test_wrong_engine_version_blocks(self):
        temp, root = self.make_repo(version="30.1")
        with temp, self.assertRaises(RuntimeManifestError):
            load_current_rule_assets(root)


    def test_v31_runtime_preflights_all_six_assets_before_lookup(self):
        from tools.v31.registry_runtime import run_auxiliary_registry_gate

        repo_root = Path(__file__).resolve().parents[2]
        result = run_auxiliary_registry_gate(
            repo_root,
            ["3×150+2×70"],
            execution_id="v31-integration-001",
            input_fingerprint="sha256:integration-fixture",
        )
        self.assertEqual(result["engine_version"], "31.0.0")
        self.assertEqual(len(result["loaded_rule_assets"]), 6)
        self.assertEqual(result["gate"]["status"], "PASS")
        self.assertTrue(result["release_allowed"])

    def test_legacy_assets_cannot_be_added_as_fallback(self):
        temp, root = self.make_repo()
        with temp:
            result = load_current_rule_assets(root)
            self.assertFalse(result["legacy_fallback_enabled"])
            self.assertEqual(result["engine_version"], "31.0.0")


if __name__ == "__main__":
    unittest.main()
