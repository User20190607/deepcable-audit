"""V31 runtime entry point: load inherited registries, execute lookups, then gate."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from tools.v31.inherited_registry_loader import (
    load_inherited_registries,
    validate_auxiliary_cable,
)
from tools.v31.registry_execution_gate import validate_registry_execution


def run_auxiliary_registry_gate(
    repo_root: str | Path,
    cable_models: list[str],
    *,
    execution_id: str,
    input_fingerprint: str,
) -> dict[str, Any]:
    """Execute both canonical V30.1 registry lookups for every supplied cable.

    A lookup result is aggregated per registry. Missing files/hash mismatch raise
    RegistryLoadError and must be treated as BLOCK by the caller.
    """
    registries = load_inherited_registries(repo_root)
    per_model = [
        validate_auxiliary_cable(registries, model)
        for model in cable_models
    ]

    aux_results = [item["auxiliary_registry"] for item in per_model]
    nominal_results = [item["nominal_size_registry"] for item in per_model]
    aux_match = all(item["match_result"] == "MATCH" for item in aux_results)
    nominal_match = all(item["match_result"] == "MATCH" for item in nominal_results)

    aux_meta = registries["Auxiliary Core Sizing Registry"]
    nominal_meta = registries["Conductor Nominal Size Registry"]
    evidence = [
        {
            "registry_name": "Auxiliary Core Sizing Registry",
            "registry_version": aux_meta["registry_version"],
            "registry_hash": aux_meta["registry_hash"],
            "lookup_key": ";".join(cable_models),
            "lookup_performed": True,
            "match_result": "MATCH" if aux_match else next(
                item["match_result"] for item in aux_results if item["match_result"] != "MATCH"
            ),
            "matched_rule_id": " | ".join(
                item["matched_rule_id"] for item in aux_results
                if item["matched_rule_id"]
            ) or None,
            "execution_id": execution_id,
            "input_fingerprint": input_fingerprint,
        },
        {
            "registry_name": "Conductor Nominal Size Registry",
            "registry_version": nominal_meta["registry_version"],
            "registry_hash": nominal_meta["registry_hash"],
            "lookup_key": ";".join(cable_models),
            "lookup_performed": True,
            "match_result": "MATCH" if nominal_match else "NO_MATCH",
            "matched_rule_id": "CONDUCTOR-NOMINAL-SIZE-REGISTRY:v1.0.0" if nominal_match else None,
            "execution_id": execution_id,
            "input_fingerprint": input_fingerprint,
        },
    ]
    task_features = {
        "has_auxiliary_cores": True,
        "execution_id": execution_id,
        "input_fingerprint": input_fingerprint,
    }
    gate = validate_registry_execution(task_features, evidence)
    return {
        "gate": gate.to_dict(),
        "registries": {
            "Auxiliary Core Sizing Registry": {
                "version": aux_meta["registry_version"],
                "hash": aux_meta["registry_hash"],
                "source_path": aux_meta["source_path"],
            },
            "Conductor Nominal Size Registry": {
                "version": nominal_meta["registry_version"],
                "hash": nominal_meta["registry_hash"],
                "source_path": nominal_meta["source_path"],
            },
        },
        "per_model_results": per_model,
        "release_allowed": gate.status == "PASS" and all(
            item["overall_registry_match"] for item in per_model
        ),
    }
