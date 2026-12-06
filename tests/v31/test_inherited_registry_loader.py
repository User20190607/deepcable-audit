import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.v31.inherited_registry_loader import (
    RegistryLoadError,
    load_inherited_registries,
    parse_auxiliary_cable_model,
    lookup_auxiliary_pairing,
    lookup_nominal_sections,
)


def git_blob_sha(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


class InheritedRegistryTests(unittest.TestCase):
    def build_repo(self, tamper=False, crlf_worktree=False):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        aux = {
            "registry_id": "AUXILIARY-CORE-SIZING-REGISTRY",
            "version": "1.0.0",
            "structures": ["3+1", "3+2", "4+1"],
            "entries": [{
                "main_section_mm2": "150",
                "auxiliary_section_each_mm2": "70",
                "common_models": {"3+2": "3×150+2×70"}
            }],
            "footnotes": {"150": "注2"}
        }
        nominal = {
            "registry_id": "CONDUCTOR-NOMINAL-SIZE-REGISTRY",
            "version": "1.0.0",
            "values_mm2": ["25", "50", "70", "95", "150", "185"]
        }
        paths = {
            "aux": "V30.1/v30core/rules/auxiliary_core_sizing_registry.json",
            "nominal": "V30.1/v30core/rules/conductor_nominal_size_registry.json"
        }
        entries = []
        for key, data, name, rid in [
            ("aux", aux, "Auxiliary Core Sizing Registry", "AUXILIARY-CORE-SIZING-REGISTRY"),
            ("nominal", nominal, "Conductor Nominal Size Registry", "CONDUCTOR-NOMINAL-SIZE-REGISTRY"),
        ]:
            path = root / paths[key]
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
            worktree_raw = raw.replace(b"\n", b"\r\n") if crlf_worktree else raw
            path.write_bytes(worktree_raw)
            expected = git_blob_sha(raw)
            if tamper and key == "aux":
                expected = "0" * 40
            entries.append({
                "registry_name": name,
                "registry_id": rid,
                "source_ref": "V30.1",
                "source_path": paths[key],
                "registry_version": "1.0.0",
                "expected_git_blob_sha": expected
            })
        manifest_path = root / "registries/v31/inherited_registry_manifest.v1.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps({"status": "ACTIVE", "registries": entries}), encoding="utf-8")
        return temp, root

    def test_loads_manifest_and_both_registries(self):
        temp, root = self.build_repo()
        with temp:
            loaded = load_inherited_registries(root)
            self.assertEqual(len(loaded), 2)

    def test_crlf_worktree_matches_canonical_git_blob(self):
        temp, root = self.build_repo(crlf_worktree=True)
        with temp:
            loaded = load_inherited_registries(root)
            self.assertEqual(len(loaded), 2)

    def test_hash_mismatch_fails_closed(self):
        temp, root = self.build_repo(tamper=True)
        with temp:
            with self.assertRaises(RegistryLoadError):
                load_inherited_registries(root)

    def test_parser_reads_three_plus_two(self):
        parsed = parse_auxiliary_cable_model("3×150+2×70")
        self.assertEqual(parsed["structure"], "3+2")
        self.assertEqual(parsed["main_section_mm2"], "150")
        self.assertEqual(parsed["auxiliary_sections_mm2"], ["70", "70"])

    def test_exact_auxiliary_pairing_matches(self):
        registry = {
            "structures": ["3+2"],
            "entries": [{
                "main_section_mm2": "150",
                "auxiliary_section_each_mm2": "70",
                "common_models": {"3+2": "3×150+2×70"}
            }]
        }
        result = lookup_auxiliary_pairing(registry, "3+2", "150", ["70", "70"])
        self.assertEqual(result["match_result"], "MATCH")
        self.assertEqual(result["footnote"], None)

    def test_nominal_sizes_match(self):
        result = lookup_nominal_sections(
            {"values_mm2": ["25", "50", "70", "95", "150", "185"]},
            ["150", "70", "70"]
        )
        self.assertEqual(result["match_result"], "MATCH")


if __name__ == "__main__":
    unittest.main()
