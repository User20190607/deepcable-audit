"""Load and execute the canonical V30.1 registries inherited by V31.

The loader fails closed on missing files, changed Git blob hashes, wrong registry
IDs, or malformed data. It never synthesizes registry entries.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

MANIFEST_RELATIVE_PATH = Path("registries/v31/inherited_registry_manifest.v1.json")


class RegistryLoadError(RuntimeError):
    pass


def _git_blob_sha(content: bytes) -> str:
    header = f"blob {len(content)}\0".encode("ascii")
    return hashlib.sha1(header + content).hexdigest()


def _repository_git_blob_sha(root: Path, path: Path, content: bytes) -> str:
    """Return the Git object hash expected for this worktree file.

    ``git hash-object`` applies repository clean filters, including
    ``core.autocrlf``. The normalized fallback is only for non-Git fixtures.
    """
    try:
        relative = path.relative_to(root).as_posix()
        completed = subprocess.run(
            ["git", "hash-object", "--", relative],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=30,
        )
        if completed.returncode == 0:
            candidate = completed.stdout.decode("ascii", errors="strict").strip().lower()
            if re.fullmatch(r"[0-9a-f]{40}", candidate):
                return candidate
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        pass
    normalized = content.replace(b"\r\n", b"\n")
    return _git_blob_sha(normalized)


def load_inherited_registries(repo_root: str | Path) -> dict[str, dict[str, Any]]:
    root = Path(repo_root).resolve()
    manifest_path = root / MANIFEST_RELATIVE_PATH
    if not manifest_path.is_file():
        raise RegistryLoadError(f"Registry manifest missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "ACTIVE":
        raise RegistryLoadError("Inherited registry manifest is not ACTIVE")

    loaded: dict[str, dict[str, Any]] = {}
    for item in manifest.get("registries", []):
        name = item["registry_name"]
        path = (root / item["source_path"]).resolve()
        if root not in path.parents:
            raise RegistryLoadError(f"Registry path escapes repository: {item['source_path']}")
        if not path.is_file():
            raise RegistryLoadError(f"Required registry missing: {item['source_path']}")
        raw = path.read_bytes()
        actual_sha = _repository_git_blob_sha(root, path, raw)
        if actual_sha != item["expected_git_blob_sha"]:
            raise RegistryLoadError(
                f"Registry hash mismatch for {name}: expected "
                f"{item['expected_git_blob_sha']}, got {actual_sha}"
            )
        data = json.loads(raw.decode("utf-8"))
        if data.get("registry_id") != item["registry_id"]:
            raise RegistryLoadError(f"Registry ID mismatch for {name}")
        if data.get("version") != item["registry_version"]:
            raise RegistryLoadError(f"Registry version mismatch for {name}")
        loaded[name] = {
            "data": data,
            "registry_version": item["registry_version"],
            "registry_hash": actual_sha,
            "source_path": item["source_path"],
        }

    required = {
        "Conductor Nominal Size Registry",
        "Auxiliary Core Sizing Registry",
        "Computer & Instrumentation Shielded Cable Registry",
    }
    if not required.issubset(loaded):
        raise RegistryLoadError(f"Manifest does not include required registries: {required - set(loaded)}")
    return loaded


def _decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise RegistryLoadError(f"Invalid nominal section value: {value!r}") from exc


def lookup_nominal_sections(registry: dict[str, Any], sections: list[str]) -> dict[str, Any]:
    allowed = {_decimal(value) for value in registry["values_mm2"]}
    results = []
    for value in sections:
        number = _decimal(value)
        results.append({
            "section_mm2": str(number),
            "match_result": "MATCH" if number in allowed else "NO_MATCH",
        })
    overall = "MATCH" if all(x["match_result"] == "MATCH" for x in results) else "NO_MATCH"
    return {
        "match_result": overall,
        "matched_rule_id": "CONDUCTOR-NOMINAL-SIZE-REGISTRY:v1.0.0" if overall == "MATCH" else None,
        "sections": results,
    }


def lookup_auxiliary_pairing(
    registry: dict[str, Any], structure: str, main_section: str, auxiliary_sections: list[str]
) -> dict[str, Any]:
    if structure not in registry.get("structures", []):
        return {"match_result": "NO_MATCH", "matched_rule_id": None, "reason": "Unsupported structure"}
    main = _decimal(main_section)
    aux = [_decimal(value) for value in auxiliary_sections]
    entries = [entry for entry in registry["entries"] if _decimal(entry["main_section_mm2"]) == main]
    if not entries:
        return {"match_result": "NO_MATCH", "matched_rule_id": None, "reason": "Main section absent from registry"}
    entry = entries[0]
    expected_each = _decimal(entry["auxiliary_section_each_mm2"])
    expected_count = int(structure.split("+")[1])
    if len(aux) != expected_count:
        return {"match_result": "CONFLICT", "matched_rule_id": None, "reason": "Auxiliary core count does not match structure"}
    if all(value == expected_each for value in aux):
        result = "MATCH"
    elif any(value < expected_each for value in aux):
        result = "UNDERSIZE"
    else:
        result = "OVERSIZE"
    rule_id = f"AUX-{structure.replace('+', 'P')}-{main}-{expected_each}"
    return {
        "match_result": result,
        "matched_rule_id": rule_id if result == "MATCH" else None,
        "main_section_mm2": str(main),
        "expected_auxiliary_section_each_mm2": str(expected_each),
        "actual_auxiliary_sections_mm2": [str(value) for value in aux],
        "common_model": entry["common_models"][structure],
        "normative_status": "USER_SUPPLIED_COMMON_PAIRING_NOT_STANDARD_MANDATORY",
        "footnote": registry.get("footnotes", {}).get(str(main)),
    }


def parse_auxiliary_cable_model(model: str) -> dict[str, Any]:
    """Parse forms such as 3×150+2×70; returns normalized numeric fields."""
    cleaned = model.replace(" ", "").replace("＊", "*").replace("×", "*")
    match = re.search(
        r"(?P<main_count>\d+)\*(?P<main>\d+(?:\.\d+)?)\+(?P<aux_count>\d+)\*(?P<aux>\d+(?:\.\d+)?)",
        cleaned,
    )
    if not match:
        raise ValueError(f"Not an explicit auxiliary-core model: {model}")
    main_count = int(match.group("main_count"))
    aux_count = int(match.group("aux_count"))
    return {
        "structure": f"{main_count}+{aux_count}",
        "main_count": main_count,
        "aux_count": aux_count,
        "main_section_mm2": match.group("main"),
        "auxiliary_sections_mm2": [match.group("aux")] * aux_count,
    }


def validate_auxiliary_cable(registries: dict[str, dict[str, Any]], model: str) -> dict[str, Any]:
    parsed = parse_auxiliary_cable_model(model)
    aux_result = lookup_auxiliary_pairing(
        registries["Auxiliary Core Sizing Registry"]["data"],
        parsed["structure"],
        parsed["main_section_mm2"],
        parsed["auxiliary_sections_mm2"],
    )
    nominal_sections = [parsed["main_section_mm2"], *parsed["auxiliary_sections_mm2"]]
    nominal_result = lookup_nominal_sections(
        registries["Conductor Nominal Size Registry"]["data"], nominal_sections
    )
    return {
        "model": model,
        "structure": parsed["structure"],
        "auxiliary_registry": aux_result,
        "nominal_size_registry": nominal_result,
        "overall_registry_match": (
            aux_result["match_result"] == "MATCH"
            and nominal_result["match_result"] == "MATCH"
        ),
    }


COMPUTER_INSTRUMENTATION_SHIELDED_CABLE = "Computer & Instrumentation Shielded Cable Registry"


def validate_computer_instrumentation_model(
    registries: dict[str, dict[str, Any]], model: str
) -> dict[str, Any]:
    """Resolve an exact computer/instrumentation cable model from its registry.

    This is intentionally an exact-model lookup. It does not infer a model,
    voltage, shielding material, or standard from partial substrings.
    """
    loaded = registries.get(COMPUTER_INSTRUMENTATION_SHIELDED_CABLE)
    if loaded is None:
        raise RegistryLoadError(
            "Computer & Instrumentation Shielded Cable Registry was not loaded"
        )
    data = loaded["data"]
    normalized = re.sub(r"\\s+", "", model).upper()
    known_models = {item["model"].upper(): item for item in data["model_structures"]}
    item = known_models.get(normalized)
    if item is None:
        return {
            "model": model,
            "match_result": "NO_MATCH",
            "classification": "COMPUTER_INSTRUMENTATION_CANDIDATE",
            "action": "HOLD",
            "reason": "No exact model entry; do not infer structure or voltage.",
            "registry_version": loaded["registry_version"],
            "registry_hash": loaded["registry_hash"],
        }
    return {
        "model": model,
        "match_result": "MATCH",
        "classification": "COMPUTER_INSTRUMENTATION_SHIELDED_CABLE",
        "structure": item,
        "voltage_reference": item.get("voltage_reference"),
        "voltage_reference_status": item.get("voltage_reference_status"),
        "automatic_voltage_completion": False,
        "registry_version": loaded["registry_version"],
        "registry_hash": loaded["registry_hash"],
    }
