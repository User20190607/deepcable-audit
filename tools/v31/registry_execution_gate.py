"""Mandatory registry execution gate for V31.

This module validates evidence that deterministic registry lookups actually ran.
It does not contain or invent registry tables.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Iterable

AUXILIARY_CORE_SIZING = "Auxiliary Core Sizing Registry"
CONDUCTOR_NOMINAL_SIZE = "Conductor Nominal Size Registry"
COMPUTER_INSTRUMENTATION_SHIELDED_CABLE = "Computer & Instrumentation Shielded Cable Registry"

VALID_RESULTS = {"MATCH", "NO_MATCH", "OVERSIZE", "UNDERSIZE", "CONFLICT", "ERROR"}


@dataclass(frozen=True)
class GateIssue:
    code: str
    registry_name: str
    message: str


@dataclass(frozen=True)
class GateResult:
    status: str
    required_registries: tuple[str, ...]
    verified_registries: tuple[str, ...]
    issues: tuple[GateIssue, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "required_registries": list(self.required_registries),
            "verified_registries": list(self.verified_registries),
            "issues": [asdict(issue) for issue in self.issues],
            "release_allowed": self.status == "PASS",
        }


def required_registries(task_features: dict[str, Any]) -> tuple[str, ...]:
    """Return mandatory registries based on explicit parsed task features."""
    required: list[str] = []
    if task_features.get("has_auxiliary_cores") is True:
        required.extend((AUXILIARY_CORE_SIZING, CONDUCTOR_NOMINAL_SIZE))
    elif task_features.get("nominal_size_validation") is True:
        required.append(CONDUCTOR_NOMINAL_SIZE)
    if task_features.get("computer_instrumentation_shielded_cable") is True:
        if COMPUTER_INSTRUMENTATION_SHIELDED_CABLE not in required:
            required.append(COMPUTER_INSTRUMENTATION_SHIELDED_CABLE)
    # Preserve caller-declared additional mandatory registries.
    for name in task_features.get("additional_required_registries", ()):
        if isinstance(name, str) and name and name not in required:
            required.append(name)
    return tuple(required)


def validate_registry_execution(
    task_features: dict[str, Any],
    registry_evidence: Iterable[dict[str, Any]] | None,
) -> GateResult:
    """Fail closed unless every required registry lookup has auditable evidence."""
    required = required_registries(task_features)
    evidence_by_name: dict[str, dict[str, Any]] = {}
    issues: list[GateIssue] = []

    for item in registry_evidence or ():
        if not isinstance(item, dict):
            issues.append(GateIssue("INVALID_EVIDENCE", "", "Evidence entry must be an object."))
            continue
        name = item.get("registry_name")
        if not isinstance(name, str) or not name:
            issues.append(GateIssue("MISSING_REGISTRY_NAME", "", "Registry evidence has no registry_name."))
            continue
        if name in evidence_by_name:
            issues.append(GateIssue("DUPLICATE_EVIDENCE", name, "Multiple evidence entries for one registry are ambiguous."))
            continue
        evidence_by_name[name] = item

    verified: list[str] = []
    for name in required:
        item = evidence_by_name.get(name)
        if item is None:
            issues.append(GateIssue("REGISTRY_NOT_QUERIED", name, "Required registry lookup evidence is missing."))
            continue
        if item.get("lookup_performed") is not True:
            issues.append(GateIssue("LOOKUP_NOT_PERFORMED", name, "Registry lookup was not explicitly recorded as performed."))
            continue
        for field in ("registry_version", "registry_hash", "lookup_key", "execution_id", "input_fingerprint"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                issues.append(GateIssue("MISSING_PROVENANCE", name, f"Missing required provenance field: {field}."))
        if task_features.get("execution_id") and item.get("execution_id") != task_features["execution_id"]:
            issues.append(GateIssue("EXECUTION_ID_MISMATCH", name, "Evidence belongs to a different execution."))
        if task_features.get("input_fingerprint") and item.get("input_fingerprint") != task_features["input_fingerprint"]:
            issues.append(GateIssue("INPUT_FINGERPRINT_MISMATCH", name, "Evidence is not bound to the current task input."))
        result = item.get("match_result")
        if result not in VALID_RESULTS:
            issues.append(GateIssue("INVALID_MATCH_RESULT", name, "Unknown or missing match_result."))
            continue
        if result != "MATCH":
            issues.append(GateIssue("REGISTRY_RESULT_NOT_MATCH", name, f"Registry result is {result}; release is blocked pending adjudication."))
            continue
        if not isinstance(item.get("matched_rule_id"), str) or not item["matched_rule_id"].strip():
            issues.append(GateIssue("MISSING_RULE_ID", name, "MATCH requires matched_rule_id."))
            continue
        if not any(issue.registry_name == name for issue in issues):
            verified.append(name)

    status = "PASS" if not issues and len(verified) == len(required) else "BLOCK"
    return GateResult(status, required, tuple(verified), tuple(issues))


def assert_registry_execution(
    task_features: dict[str, Any],
    registry_evidence: Iterable[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Convenience entry point for workflow runtimes."""
    result = validate_registry_execution(task_features, registry_evidence)
    payload = result.to_dict()
    if result.status != "PASS":
        payload["error_code"] = "MANDATORY_REGISTRY_GATE_BLOCKED"
    return payload
