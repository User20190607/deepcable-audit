"""V31 Rule Freeze and append-only Decision Log.

Hashes are computed from the bytes actually read. Caller-supplied hashes are
never accepted as the source of truth. Freeze records are create-once files;
decision events form a tamper-evident hash chain.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

TOOL_VERSION = "0.1.0"
SCHEMA_VERSION = "1.0.0"
DECISION_STATUSES = {"CONFIRMED", "PENDING", "HOLD", "SUPERSEDED"}
GENESIS_HASH = "0" * 64


class RuleFreezeError(RuntimeError):
    """Raised when a batch cannot be safely frozen or verified."""


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_create(path: Path, data: bytes) -> None:
    """Create a file exactly once; never overwrite a prior freeze/event log."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError as exc:
        raise RuleFreezeError(f"IMMUTABLE_ARTIFACT_EXISTS: {path}") from exc
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            path.chmod(0o444)
        except OSError:
            pass
    except Exception:
        try:
            path.unlink()
        except OSError:
            pass
        raise


def _atomic_replace(path: Path, data: bytes) -> None:
    """Atomically persist the append-only log after validating its old chain."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass


def _event_hash(event_without_hash: dict[str, Any]) -> str:
    return sha256_bytes(canonical_json_bytes(event_without_hash))


def read_decision_log(path: str | Path) -> dict[str, Any]:
    log_path = Path(path)
    if not log_path.exists():
        return {"schema_version": SCHEMA_VERSION, "events": []}
    try:
        data = json.loads(log_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuleFreezeError(f"DECISION_LOG_INVALID: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise RuleFreezeError("DECISION_LOG_SCHEMA_INVALID")
    events = data.get("events")
    if not isinstance(events, list):
        raise RuleFreezeError("DECISION_LOG_EVENTS_INVALID")
    previous = GENESIS_HASH
    for index, event in enumerate(events, start=1):
        if not isinstance(event, dict):
            raise RuleFreezeError(f"DECISION_EVENT_INVALID:{index}")
        recorded_previous = event.get("previous_event_hash")
        recorded_hash = event.get("event_hash")
        body = {key: value for key, value in event.items() if key != "event_hash"}
        if recorded_previous != previous or recorded_hash != _event_hash(body):
            raise RuleFreezeError(f"DECISION_LOG_CHAIN_BROKEN:{index}")
        previous = recorded_hash
    return data


def append_decision(
    path: str | Path,
    *,
    batch_id: str,
    topic: str,
    decision: str,
    scope: str,
    decision_status: str,
    authorization_source: str,
    actor: str,
    effective_ruleset_version: str,
    supersedes_event_id: str | None = None,
) -> dict[str, Any]:
    """Append one authorized decision event; never edit an existing event."""
    required_text = {
        "batch_id": batch_id,
        "topic": topic,
        "decision": decision,
        "scope": scope,
        "authorization_source": authorization_source,
        "actor": actor,
        "effective_ruleset_version": effective_ruleset_version,
    }
    for key, value in required_text.items():
        if not isinstance(value, str) or not value.strip():
            raise RuleFreezeError(f"DECISION_FIELD_REQUIRED:{key}")
    if decision_status not in DECISION_STATUSES:
        raise RuleFreezeError(f"DECISION_STATUS_INVALID:{decision_status}")
    if decision_status == "SUPERSEDED" and not supersedes_event_id:
        raise RuleFreezeError("SUPERSEDED_REQUIRES_EVENT_REFERENCE")

    log_path = Path(path)
    log = read_decision_log(log_path)
    if log.get("batch_id") not in (None, batch_id):
        raise RuleFreezeError("DECISION_LOG_BATCH_MISMATCH")
    events = log["events"]
    previous = events[-1]["event_hash"] if events else GENESIS_HASH
    event_id = f"{batch_id}-DEC-{len(events) + 1:04d}"
    event = {
        "event_id": event_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "decision_status": decision_status,
        "topic": topic,
        "decision": decision,
        "scope": scope,
        "authorization_source": authorization_source,
        "actor": actor,
        "effective_ruleset_version": effective_ruleset_version,
        "supersedes_event_id": supersedes_event_id,
        "previous_event_hash": previous,
    }
    event["event_hash"] = _event_hash(event)
    updated = {
        "schema_version": SCHEMA_VERSION,
        "batch_id": batch_id,
        "events": [*events, event],
    }
    _atomic_replace(log_path, canonical_json_bytes(updated) + b"\n")
    return event


def _assert_matches_git_head(root: Path, path: Path, commit_ref: str = "HEAD") -> str:
    """Require rule/config bytes to match the committed repository version."""
    try:
        relative = path.relative_to(root).as_posix()
        result = subprocess.run(
            ["git", "show", f"{commit_ref}:{relative}"], cwd=root,
            capture_output=True, check=False, timeout=15,
        )
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise RuleFreezeError(f"TRUSTED_GIT_BASELINE_UNAVAILABLE:{path}") from exc
    if result.returncode != 0:
        raise RuleFreezeError(f"ARTIFACT_NOT_COMMITTED:{relative}")
    committed = result.stdout
    current = path.read_bytes()
    if committed != current:
        raise RuleFreezeError(f"UNCOMMITTED_ARTIFACT_CHANGE:{relative}")
    header = b"blob " + str(len(committed)).encode("ascii") + bytes([0])
    return hashlib.sha1(header + committed).hexdigest()


def _artifact_record(root: Path, item: dict[str, str]) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise RuleFreezeError("ARTIFACT_SPEC_INVALID")
    role, relative_path = item.get("role"), item.get("path")
    if not isinstance(role, str) or not role.strip():
        raise RuleFreezeError("ARTIFACT_ROLE_REQUIRED")
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise RuleFreezeError("ARTIFACT_PATH_REQUIRED")
    candidate = (root / relative_path).resolve()
    if root not in candidate.parents:
        raise RuleFreezeError(f"ARTIFACT_PATH_OUTSIDE_REPOSITORY:{relative_path}")
    if not candidate.is_file():
        raise RuleFreezeError(f"ARTIFACT_MISSING:{relative_path}")
    git_blob_sha = _assert_matches_git_head(root, candidate)
    return {
        "role": role,
        "path": candidate.relative_to(root).as_posix(),
        "size_bytes": candidate.stat().st_size,
        "sha256": sha256_file(candidate),
        "git_blob_sha": git_blob_sha,
    }


def _git_ref(root: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    value = result.stdout.strip()
    return value if result.returncode == 0 and value else None


def freeze_batch(
    *,
    repo_root: str | Path,
    batch_id: str,
    source_path: str | Path,
    rule_artifacts: Iterable[dict[str, str]],
    preflight_config_path: str | Path,
    preflight_evidence_path: str | Path,
    decision_log_path: str | Path,
    freeze_output_path: str | Path,
) -> dict[str, Any]:
    """Create an immutable batch freeze using hashes computed from real files.

    PENDING/HOLD decisions are preserved in the freeze but make it ineligible
    for downstream production release. This function does not grant release.
    """
    root = Path(repo_root).resolve()
    if not isinstance(batch_id, str) or not batch_id.strip():
        raise RuleFreezeError("BATCH_ID_REQUIRED")
    source = Path(source_path).resolve()
    if not source.is_file():
        raise RuleFreezeError(f"SOURCE_MISSING:{source}")
    log_path = Path(decision_log_path).resolve()
    log = read_decision_log(log_path)
    if log.get("batch_id") not in (None, batch_id):
        raise RuleFreezeError("DECISION_LOG_BATCH_MISMATCH")
    if not log["events"]:
        raise RuleFreezeError("DECISION_LOG_EMPTY")

    artifacts = [_artifact_record(root, item) for item in rule_artifacts]
    roles = [item["role"] for item in artifacts]
    if len(roles) != len(set(roles)):
        raise RuleFreezeError("DUPLICATE_ARTIFACT_ROLE")

    events = log["events"]
    pending = sum(e["decision_status"] == "PENDING" for e in events)
    holds = sum(e["decision_status"] == "HOLD" for e in events)
    source_record = {
        "path": str(source),
        "size_bytes": source.stat().st_size,
        "sha256": sha256_file(source),
    }
    preflight_config = Path(preflight_config_path).resolve()
    if not preflight_config.is_file():
        raise RuleFreezeError("PREFLIGHT_CONFIG_MISSING")
    try:
        preflight_config.relative_to(root)
    except ValueError as exc:
        raise RuleFreezeError("PREFLIGHT_CONFIG_OUTSIDE_REPOSITORY") from exc
    preflight_config_git_blob = _assert_matches_git_head(root, preflight_config)
    preflight_path = Path(preflight_evidence_path).resolve()
    if not preflight_path.is_file():
        raise RuleFreezeError("PREFLIGHT_EVIDENCE_MISSING")
    preflight = {
        "config_path": str(preflight_config),
        "config_sha256": sha256_file(preflight_config),
        "config_git_blob_sha": preflight_config_git_blob,
        "evidence_path": str(preflight_path),
        "evidence_sha256": sha256_file(preflight_path),
    }

    freeze = {
        "schema_version": SCHEMA_VERSION,
        "freeze_version": "1.0.0",
        "tool_version": TOOL_VERSION,
        "batch_id": batch_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "repository_root": str(root),
        "git_commit": _git_ref(root),
        "source": source_record,
        "rule_artifacts": sorted(artifacts, key=lambda item: item["role"]),
        "preflight_evidence": preflight,
        "decision_log": {
            "path": str(log_path),
            "event_count": len(events),
            "head_event_id": events[-1]["event_id"],
            "head_event_hash": events[-1]["event_hash"],
            "log_sha256": sha256_file(log_path) if log_path.exists() else None,
        },
        "decision_summary": {
            "confirmed": sum(e["decision_status"] == "CONFIRMED" for e in events),
            "pending": pending,
            "hold": holds,
            "superseded": sum(e["decision_status"] == "SUPERSEDED" for e in events),
        },
        "downstream_release_eligible": pending == 0 and holds == 0,
    }
    freeze["freeze_sha256"] = sha256_bytes(canonical_json_bytes(freeze))
    output = Path(freeze_output_path).resolve()
    _atomic_create(output, canonical_json_bytes(freeze) + b"\n")
    return freeze


def verify_freeze(freeze_path: str | Path) -> dict[str, Any]:
    """Verify frozen source/rule hashes and the frozen prefix of the decision log."""
    path = Path(freeze_path).resolve()
    try:
        freeze = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuleFreezeError(f"FREEZE_FILE_INVALID:{exc}") from exc
    claimed_hash = freeze.get("freeze_sha256")
    body = {key: value for key, value in freeze.items() if key != "freeze_sha256"}
    if claimed_hash != sha256_bytes(canonical_json_bytes(body)):
        raise RuleFreezeError("FREEZE_HASH_MISMATCH")

    source = Path(freeze["source"]["path"])
    if not source.is_file() or sha256_file(source) != freeze["source"]["sha256"]:
        raise RuleFreezeError("SOURCE_CHANGED_AFTER_FREEZE")

    root = Path(freeze["repository_root"]).resolve()
    for artifact in freeze["rule_artifacts"]:
        artifact_path = (root / artifact["path"]).resolve()
        if not artifact_path.is_file() or sha256_file(artifact_path) != artifact["sha256"]:
            raise RuleFreezeError(f"RULE_ARTIFACT_CHANGED:{artifact['path']}")
        if _assert_matches_git_head(root, artifact_path, freeze["git_commit"]) != artifact["git_blob_sha"]:
            raise RuleFreezeError(f"RULE_ARTIFACT_GIT_BASELINE_CHANGED:{artifact['path']}")

    preflight = freeze.get("preflight_evidence")
    if not preflight:
        raise RuleFreezeError("PREFLIGHT_EVIDENCE_NOT_FROZEN")
    config_path = Path(preflight["config_path"])
    if not config_path.is_file() or sha256_file(config_path) != preflight["config_sha256"]:
        raise RuleFreezeError("PREFLIGHT_CONFIG_CHANGED")
    if _assert_matches_git_head(root, config_path, freeze["git_commit"]) != preflight["config_git_blob_sha"]:
        raise RuleFreezeError("PREFLIGHT_CONFIG_GIT_BASELINE_CHANGED")
    preflight_path = Path(preflight["evidence_path"])
    if not preflight_path.is_file() or sha256_file(preflight_path) != preflight["evidence_sha256"]:
        raise RuleFreezeError("PREFLIGHT_EVIDENCE_CHANGED")

    log_path = Path(freeze["decision_log"]["path"])
    log = read_decision_log(log_path)
    if log.get("batch_id") != freeze["batch_id"]:
        raise RuleFreezeError("DECISION_LOG_BATCH_MISMATCH")
    count = freeze["decision_log"]["event_count"]
    if len(log["events"]) < count:
        raise RuleFreezeError("FROZEN_DECISION_PREFIX_MISSING")
    if count and log["events"][count - 1]["event_hash"] != freeze["decision_log"]["head_event_hash"]:
        raise RuleFreezeError("FROZEN_DECISION_PREFIX_CHANGED")
    return {
        "status": "PASS",
        "freeze_sha256": claimed_hash,
        "batch_id": freeze["batch_id"],
        "downstream_release_eligible": freeze["downstream_release_eligible"],
        "current_decision_events": len(log["events"]),
        "frozen_decision_events": count,
    }
