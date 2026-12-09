"""Fail-closed loader for the complete V31 runtime rule-asset set."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

RUNTIME_MANIFEST = Path("registries/v31/runtime_manifest.v1.json")
ENGINE_VERSION = "31.0.0"

EXPECTED_ASSETS = {
    "Combustion Prefix Mapping Registry": (
        "COMBUSTION_PREFIX_MAPPING_REGISTRY", "V31",
        "registries/v31/combustion_prefix_mapping_registry.v1.json",
        "registry_version", "1.2.0", "ACTIVE_USER_AUTHORIZED_RULESET",
    ),
    "Flexible Cable Type Designation Registry": (
        "FLEXIBLE_CABLE_TYPE_DESIGNATION_REGISTRY", "V31",
        "registries/v31/flexible_cable_type_designation_registry.v0.1.0.json",
        "registry_version", "0.1.0", "SOURCE_TRANSCRIPTION_DRAFT_NOT_STANDARD_VERIFIED",
    ),
    "Low Smoke Product Family Registry": (
        "LOW_SMOKE_PRODUCT_FAMILY_REGISTRY", "V31",
        "registries/v31/low_smoke_product_family_registry.v1.json",
        "registry_version", "1.0.0", "CANDIDATE_REGISTRY_NOT_PRODUCTION_ENABLED",
    ),
    "Product Identity Master Registry": (
        "PRODUCT_IDENTITY_MASTER_REGISTRY", "V31",
        "registries/v31/product_identity_master_registry.v0.1.0.json",
        "registry_version", "0.1.0", "DRAFT_CANDIDATE_NOT_PRODUCTION_ENABLED",
    ),
    "Conductor Nominal Size Registry": (
        "CONDUCTOR-NOMINAL-SIZE-REGISTRY", "V30.1",
        "V30.1/v30core/rules/conductor_nominal_size_registry.json",
        "version", "1.0.0", "provisional",
    ),
    "Voltage Profile Registry": (
        "V31_VOLTAGE_PROFILE_REGISTRY", "V31",
        "registries/v31/voltage_profile_registry.v1.json",
        "registry_version", "1.0.0", "ACTIVE_INHERITED_RULES_PINNED",
    ),
    "Auxiliary Core Sizing Registry": (
        "AUXILIARY-CORE-SIZING-REGISTRY", "V30.1",
        "V30.1/v30core/rules/auxiliary_core_sizing_registry.json",
        "version", "1.0.0", "user_reference",
    ),
}


class RuntimeManifestError(RuntimeError):
    """The V31 runtime cannot prove it loaded its pinned rule assets."""


def _git_blob_sha(root: Path, path: Path, raw: bytes) -> str:
    try:
        rel = path.relative_to(root).as_posix()
        result = subprocess.run(
            ["git", "hash-object", "--", rel],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=10,
        )
        candidate = result.stdout.decode("ascii").strip().lower()
        if result.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", candidate):
            return candidate
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        pass
    normalized = raw.replace(b"\r\n", b"\n")
    return hashlib.sha1(f"blob {len(normalized)}\0".encode("ascii") + normalized).hexdigest()


def load_current_rule_assets(repo_root: str | Path) -> dict[str, Any]:
    """Load every V31-pinned and explicitly inherited rule asset.

    No path discovery, old-version fallback, or synthetic registry construction
    is permitted. A missing, changed, duplicated, or version-mismatched asset
    raises RuntimeManifestError and must block formal release.
    """
    root = Path(repo_root).resolve()
    manifest_path = root / RUNTIME_MANIFEST
    if not manifest_path.is_file():
        raise RuntimeManifestError(f"V31 runtime manifest missing: {RUNTIME_MANIFEST}")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeManifestError(f"Cannot read V31 runtime manifest: {exc}") from exc

    if manifest.get("manifest_id") != "V31_CURRENT_RUNTIME_RULE_MANIFEST":
        raise RuntimeManifestError("Unexpected runtime manifest identity")
    if manifest.get("status") != "ACTIVE":
        raise RuntimeManifestError("V31 runtime manifest is not ACTIVE")
    if manifest.get("engine_version") != ENGINE_VERSION:
        raise RuntimeManifestError(
            f"Engine version mismatch: expected {ENGINE_VERSION}, "
            f"manifest declares {manifest.get('engine_version')!r}"
        )

    entries = manifest.get("registries")
    if not isinstance(entries, list) or not entries:
        raise RuntimeManifestError("Runtime manifest has no registry entries")

    loaded: dict[str, Any] = {}
    paths: set[str] = set()
    for entry in entries:
        try:
            name = entry["registry_name"]
            rel = entry["source_path"]
            expected_hash = entry["expected_git_blob_sha"]
            expected_id = entry["registry_id"]
            version_field = entry["version_field"]
            expected_version = entry["registry_version"]
            expected_status = entry["expected_status"]
        except (KeyError, TypeError) as exc:
            raise RuntimeManifestError(f"Malformed registry manifest entry: {entry!r}") from exc

        if name in loaded or rel in paths:
            raise RuntimeManifestError(f"Duplicate registry name or path: {name!r}, {rel!r}")
        expected = EXPECTED_ASSETS.get(name)
        actual_binding = (
            expected_id, entry.get("source_version"), rel,
            version_field, str(expected_version), expected_status,
        )
        if expected is None or actual_binding != expected:
            raise RuntimeManifestError(
                f"Forbidden V31 rule source binding for {name}: {actual_binding!r}"
            )
        paths.add(rel)
        path = (root / rel).resolve()
        if root not in path.parents:
            raise RuntimeManifestError(f"Registry path escapes repository: {rel}")
        if not path.is_file():
            raise RuntimeManifestError(f"Required V31 rule asset missing: {rel}")

        raw = path.read_bytes()
        actual_hash = _git_blob_sha(root, path, raw)
        if actual_hash != expected_hash:
            raise RuntimeManifestError(
                f"Rule asset hash mismatch for {name}: "
                f"expected {expected_hash}, got {actual_hash}"
            )
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeManifestError(f"Invalid JSON in {rel}: {exc}") from exc

        if data.get("registry_id") != expected_id:
            raise RuntimeManifestError(f"Registry ID mismatch for {name}")
        if str(data.get(version_field)) != str(expected_version):
            raise RuntimeManifestError(f"Registry version mismatch for {name}")
        if data.get("status") != expected_status:
            raise RuntimeManifestError(
                f"Registry status mismatch for {name}: expected {expected_status!r}, "
                f"got {data.get('status')!r}"
            )

        loaded[name] = {
            "data": data,
            "registry_id": expected_id,
            "registry_version": str(expected_version),
            "registry_hash": actual_hash,
            "source_version": entry["source_version"],
            "source_path": rel,
            "status": expected_status,
            "production_enabled": expected_status in {
                "ACTIVE", "ACTIVE_USER_AUTHORIZED_RULESET", "ACTIVE_INHERITED_RULES_PINNED"
            },
        }

    required = {
        "Combustion Prefix Mapping Registry",
        "Flexible Cable Type Designation Registry",
        "Low Smoke Product Family Registry",
        "Product Identity Master Registry",
        "Conductor Nominal Size Registry",
        "Auxiliary Core Sizing Registry",
        "Voltage Profile Registry",
    }
    if set(loaded) != required:
        raise RuntimeManifestError(
            f"V31 registry inventory mismatch; missing={required - set(loaded)}, "
            f"unexpected={set(loaded) - required}"
        )

    return {
        "engine_version": ENGINE_VERSION,
        "manifest_version": manifest["manifest_version"],
        "manifest_path": RUNTIME_MANIFEST.as_posix(),
        "registries": loaded,
        "legacy_fallback_enabled": False,
    }
