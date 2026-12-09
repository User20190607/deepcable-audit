"""V31 deterministic preflight and fail-fast contract.

This module implements check ``ENV-001``. It validates the runtime, input and
registry integrity, script syntax, filesystem capabilities, Excel availability,
and optionally a test command. A blocking result stops later checks and never
creates Gate, sign-off, audit, or workbook outputs.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from tools.v31.current_rule_assets import (
    RUNTIME_MANIFEST,
    RuntimeManifestError,
    load_current_rule_assets,
)
from tools.v31.inherited_registry_loader import (
    MANIFEST_RELATIVE_PATH,
    RegistryLoadError,
    load_inherited_registries,
)

CHECK_ID = "ENV-001"
TOOL_VERSION = "1.0.0"
CONFIG_SCHEMA_VERSION = "1.0.0"
DEFAULT_PYTHON = (3, 11)
DEFAULT_DEPENDENCIES = ("openpyxl", "pytest")
DEFAULT_OUTPUT_DIR = "outputs/v31_preflight"
DEFAULT_EVIDENCE_PATH = "outputs/v31_preflight/preflight_evidence.json"
DEFAULT_TEST_TIMEOUT_SECONDS = 300
_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
_ALLOWED_STATUSES = {"PASS", "WARN", "BLOCK", "NOT_APPLICABLE"}


class PreflightConfigError(ValueError):
    """Raised when a preflight contract is malformed."""


@dataclass(frozen=True)
class ArtifactSpec:
    role: str
    path: str
    expected_sha256: str
    expected_version: str | None = None
    version_field: str | None = None
    utf8: bool = False

    @classmethod
    def from_mapping(cls, role: str, value: Mapping[str, Any]) -> "ArtifactSpec":
        if not isinstance(value, Mapping):
            raise PreflightConfigError(f"{role} artifact must be an object")
        path = value.get("path")
        expected = value.get("expected_sha256")
        if not isinstance(path, str) or not path.strip():
            raise PreflightConfigError(f"{role} artifact requires a non-empty path")
        if not isinstance(expected, str) or not _SHA256_RE.fullmatch(expected.lower()):
            raise PreflightConfigError(
                f"{role} artifact {path!r} requires a 64-character expected_sha256"
            )
        expected_version = value.get("expected_version")
        version_field = value.get("version_field")
        if expected_version is not None and not isinstance(expected_version, str):
            raise PreflightConfigError(f"{role} artifact {path!r} expected_version must be text")
        if version_field is not None and not isinstance(version_field, str):
            raise PreflightConfigError(f"{role} artifact {path!r} version_field must be text")
        return cls(
            role=role,
            path=path,
            expected_sha256=expected.lower(),
            expected_version=expected_version,
            version_field=version_field,
            utf8=bool(value.get("utf8", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BaselineTestEvidence:
    exit_code: int
    stdout_sha256: str
    stderr_sha256: str

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any] | None) -> "BaselineTestEvidence | None":
        if value is None:
            return None
        if not isinstance(value, Mapping):
            raise PreflightConfigError("baseline_test must be an object")
        exit_code = value.get("exit_code")
        stdout_sha = value.get("stdout_sha256", hashlib.sha256(b"").hexdigest())
        stderr_sha = value.get("stderr_sha256", hashlib.sha256(b"").hexdigest())
        if not isinstance(exit_code, int):
            raise PreflightConfigError("baseline_test.exit_code must be an integer")
        for key, digest in (("stdout_sha256", stdout_sha), ("stderr_sha256", stderr_sha)):
            if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest.lower()):
                raise PreflightConfigError(f"baseline_test.{key} must be SHA-256")
        return cls(exit_code, stdout_sha.lower(), stderr_sha.lower())


@dataclass(frozen=True)
class PreflightConfig:
    source_artifacts: tuple[ArtifactSpec, ...]
    rule_artifacts: tuple[ArtifactSpec, ...]
    registry_manifests: tuple[ArtifactSpec, ...]
    output_dir: str = DEFAULT_OUTPUT_DIR
    evidence_path: str = DEFAULT_EVIDENCE_PATH
    excel_artifacts: tuple[ArtifactSpec, ...] = ()
    python_major: int = DEFAULT_PYTHON[0]
    python_minor: int = DEFAULT_PYTHON[1]
    dependencies: tuple[str, ...] = DEFAULT_DEPENDENCIES
    syntax_targets: tuple[str, ...] = ("tools/v31", "tests/v31")
    test_entry: str = "tests/v31"
    test_command: tuple[str, ...] | None = None
    test_timeout_seconds: int = DEFAULT_TEST_TIMEOUT_SECONDS
    baseline_test: BaselineTestEvidence | None = None

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "PreflightConfig":
        if not isinstance(value, Mapping):
            raise PreflightConfigError("preflight config must be a JSON object")
        if value.get("schema_version") != CONFIG_SCHEMA_VERSION:
            raise PreflightConfigError(
                f"schema_version must be {CONFIG_SCHEMA_VERSION!r}"
            )

        def artifacts(key: str, role: str) -> tuple[ArtifactSpec, ...]:
            raw = value.get(key, [])
            if not isinstance(raw, list):
                raise PreflightConfigError(f"{key} must be an array")
            return tuple(ArtifactSpec.from_mapping(role, item) for item in raw)

        python = value.get("python", {"major": DEFAULT_PYTHON[0], "minor": DEFAULT_PYTHON[1]})
        if not isinstance(python, Mapping):
            raise PreflightConfigError("python must be an object")
        python_major = python.get("major", DEFAULT_PYTHON[0])
        python_minor = python.get("minor", DEFAULT_PYTHON[1])
        if not isinstance(python_major, int) or not isinstance(python_minor, int):
            raise PreflightConfigError("python.major and python.minor must be integers")

        dependencies = value.get("dependencies", list(DEFAULT_DEPENDENCIES))
        syntax_targets = value.get("syntax_targets", ["tools/v31", "tests/v31"])
        test_command = value.get("test_command")
        for key, items in (("dependencies", dependencies), ("syntax_targets", syntax_targets)):
            if not isinstance(items, list) or not all(isinstance(item, str) and item for item in items):
                raise PreflightConfigError(f"{key} must be an array of non-empty strings")
        if test_command is not None and (
            not isinstance(test_command, list)
            or not test_command
            or not all(isinstance(item, str) and item for item in test_command)
        ):
            raise PreflightConfigError("test_command must be null or a non-empty string array")

        output_dir = value.get("output_dir", DEFAULT_OUTPUT_DIR)
        evidence_path = value.get("evidence_path", DEFAULT_EVIDENCE_PATH)
        test_entry = value.get("test_entry", "tests/v31")
        for key, item in (
            ("output_dir", output_dir),
            ("evidence_path", evidence_path),
            ("test_entry", test_entry),
        ):
            if not isinstance(item, str) or not item.strip():
                raise PreflightConfigError(f"{key} must be a non-empty path string")

        timeout = value.get("test_timeout_seconds", DEFAULT_TEST_TIMEOUT_SECONDS)
        if not isinstance(timeout, int) or timeout <= 0:
            raise PreflightConfigError("test_timeout_seconds must be a positive integer")

        config = cls(
            source_artifacts=artifacts("source_artifacts", "source"),
            rule_artifacts=artifacts("rule_artifacts", "rule"),
            registry_manifests=artifacts("registry_manifests", "registry"),
            output_dir=output_dir,
            evidence_path=evidence_path,
            excel_artifacts=artifacts("excel_artifacts", "excel"),
            python_major=python_major,
            python_minor=python_minor,
            dependencies=tuple(dependencies),
            syntax_targets=tuple(syntax_targets),
            test_entry=test_entry,
            test_command=tuple(test_command) if test_command is not None else None,
            test_timeout_seconds=timeout,
            baseline_test=BaselineTestEvidence.from_mapping(value.get("baseline_test")),
        )
        config.validate()
        return config

    def validate(self) -> None:
        if not self.source_artifacts:
            raise PreflightConfigError("at least one source_artifacts entry is required")
        if not self.rule_artifacts:
            raise PreflightConfigError("at least one rule_artifacts entry is required")
        if not self.registry_manifests:
            raise PreflightConfigError("at least one registry_manifests entry is required")
        for artifact in (*self.rule_artifacts, *self.registry_manifests):
            if not artifact.expected_version or not artifact.version_field:
                raise PreflightConfigError(
                    f"{artifact.role} artifact {artifact.path!r} requires expected_version and version_field"
                )
        if self.baseline_test is not None and self.test_command is None:
            raise PreflightConfigError("baseline_test requires test_command")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": CONFIG_SCHEMA_VERSION,
            "source_artifacts": [item.to_dict() for item in self.source_artifacts],
            "rule_artifacts": [item.to_dict() for item in self.rule_artifacts],
            "registry_manifests": [item.to_dict() for item in self.registry_manifests],
            "excel_artifacts": [item.to_dict() for item in self.excel_artifacts],
            "output_dir": self.output_dir,
            "evidence_path": self.evidence_path,
            "python": {"major": self.python_major, "minor": self.python_minor},
            "dependencies": list(self.dependencies),
            "syntax_targets": list(self.syntax_targets),
            "test_entry": self.test_entry,
            "test_command": list(self.test_command) if self.test_command else None,
            "test_timeout_seconds": self.test_timeout_seconds,
            "baseline_test": asdict(self.baseline_test) if self.baseline_test else None,
        }
@dataclass
class StepResult:
    step_id: str
    status: str
    message: str
    evidence_refs: list[str] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status not in _ALLOWED_STATUSES:
            raise ValueError(f"Invalid preflight status: {self.status}")


@dataclass
class PreflightResult:
    status: str
    input_fingerprint: str
    rule_version: str
    failure_items: list[dict[str, Any]]
    steps: list[StepResult]
    started_at: str
    completed_at: str
    elapsed_ms: int
    stopped_early: bool

    @property
    def evidence_refs(self) -> list[str]:
        refs: list[str] = []
        for step in self.steps:
            for ref in step.evidence_refs:
                if ref not in refs:
                    refs.append(ref)
        return refs

    @property
    def summary(self) -> dict[str, int]:
        counts = {status.lower(): 0 for status in _ALLOWED_STATUSES}
        for step in self.steps:
            counts[step.status.lower()] += 1
        return {
            "pass": counts["pass"],
            "warn": counts["warn"],
            "block": counts["block"],
            "not_applicable": counts["not_applicable"],
            "hold": 0,
        }

    def to_dict(self) -> dict[str, Any]:
        check = {
            "check_id": CHECK_ID,
            "status": self.status,
            "input_fingerprint": self.input_fingerprint,
            "tool_version": TOOL_VERSION,
            "rule_version": self.rule_version,
            "evidence_refs": self.evidence_refs,
            "failure_items": self.failure_items,
        }
        return {
            "schema_version": "1.0.0",
            "report_type": "V31_PREFLIGHT",
            "created_at": self.completed_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "elapsed_ms": self.elapsed_ms,
            "status": self.status,
            "stopped_early": self.stopped_early,
            "checks": [check],
            "summary": self.summary,
            "steps": [asdict(step) for step in self.steps],
            "environment": {
                "python": platform.python_version(),
                "implementation": platform.python_implementation(),
                "platform": platform.platform(),
            },
        }


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def _ref(root: Path, path: Path, digest: str | None = None) -> str:
    try:
        shown = path.resolve().relative_to(root).as_posix()
    except ValueError:
        shown = path.resolve().as_posix()
    return f"file:{shown}#sha256:{digest}" if digest else f"file:{shown}"


def _dot_value(value: Any, dotted: str) -> Any:
    current = value
    for part in dotted.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current


def _artifact_check(root: Path, artifact: ArtifactSpec) -> tuple[StepResult, dict[str, Any] | None]:
    path = _resolve(root, artifact.path)
    step_id = f"ARTIFACT-{artifact.role.upper()}-{path.name}"
    if not path.is_file():
        return (
            StepResult(step_id, "BLOCK", f"Artifact missing: {path}", [_ref(root, path)], {"path": str(path)}),
            {"code": "ARTIFACT_MISSING", "message": f"{artifact.role} artifact missing: {artifact.path}"},
        )
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return (
            StepResult(step_id, "BLOCK", f"Artifact is unreadable: {path}: {exc}", [_ref(root, path)], {"path": str(path)}),
            {"code": "ARTIFACT_UNREADABLE", "message": str(exc)},
        )

    digest = _sha256(raw)
    evidence_ref = _ref(root, path, digest)
    data: dict[str, Any] = {
        "role": artifact.role,
        "path": artifact.path,
        "sha256": digest,
        "bytes": len(raw),
    }
    if digest != artifact.expected_sha256:
        return (
            StepResult(
                step_id,
                "BLOCK",
                f"SHA-256 mismatch for {artifact.path}: expected {artifact.expected_sha256}, got {digest}",
                [evidence_ref],
                data,
            ),
            {"code": "HASH_MISMATCH", "message": f"SHA-256 mismatch for {artifact.path}"},
        )

    if artifact.utf8:
        try:
            raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            return (
                StepResult(
                    step_id,
                    "BLOCK",
                    f"UTF-8 decode failed for {artifact.path}: {exc}",
                    [evidence_ref],
                    data,
                ),
                {"code": "INVALID_UTF8", "message": f"{artifact.path} is not valid UTF-8"},
            )

    if artifact.version_field:
        try:
            document = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return (
                StepResult(
                    step_id,
                    "BLOCK",
                    f"Cannot read version from {artifact.path}: {exc}",
                    [evidence_ref],
                    data,
                ),
                {"code": "VERSION_UNREADABLE", "message": f"Cannot read version from {artifact.path}"},
            )
        actual_version = _dot_value(document, artifact.version_field)
        data["version"] = actual_version
        data["version_field"] = artifact.version_field
        if actual_version is None:
            return (
                StepResult(
                    step_id,
                    "BLOCK",
                    f"Version field {artifact.version_field!r} missing in {artifact.path}",
                    [evidence_ref],
                    data,
                ),
                {"code": "VERSION_MISSING", "message": f"Version field missing in {artifact.path}"},
            )
        if artifact.expected_version is not None and str(actual_version) != artifact.expected_version:
            return (
                StepResult(
                    step_id,
                    "BLOCK",
                    f"Version mismatch for {artifact.path}: expected {artifact.expected_version}, got {actual_version}",
                    [evidence_ref],
                    data,
                ),
                {"code": "VERSION_MISMATCH", "message": f"Version mismatch for {artifact.path}"},
            )
    elif artifact.expected_version is not None:
        data["version"] = artifact.expected_version

    return StepResult(step_id, "PASS", f"Verified {artifact.role} artifact: {artifact.path}", [evidence_ref], data), None
def _runtime_step(config: PreflightConfig) -> tuple[StepResult, dict[str, Any] | None]:
    expected = f"{config.python_major}.{config.python_minor}"
    actual = f"{sys.version_info.major}.{sys.version_info.minor}"
    data = {"expected": expected, "actual": actual, "executable": sys.executable}
    if (sys.version_info.major, sys.version_info.minor) != (config.python_major, config.python_minor):
        return (
            StepResult("RUNTIME-PYTHON", "BLOCK", f"Python {expected} required; got {actual}", [], data),
            {"code": "PYTHON_VERSION_MISMATCH", "message": f"Python {expected} required; got {actual}"},
        )
    return StepResult("RUNTIME-PYTHON", "PASS", f"Python {actual}", [], data), None


def _dependency_step(config: PreflightConfig) -> tuple[StepResult, dict[str, Any] | None]:
    versions: dict[str, str | None] = {}
    failures: list[str] = []
    for name in config.dependencies:
        try:
            module = importlib.import_module(name)
            versions[name] = str(getattr(module, "__version__", "unknown"))
        except Exception as exc:
            versions[name] = None
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    if failures:
        return (
            StepResult("RUNTIME-DEPENDENCIES", "BLOCK", "Dependency import failed", [], {"versions": versions, "failures": failures}),
            {"code": "DEPENDENCY_MISSING", "message": "; ".join(failures)},
        )
    return StepResult("RUNTIME-DEPENDENCIES", "PASS", "Dependencies importable", [], {"versions": versions}), None


def _encoding_step(root: Path) -> tuple[StepResult, dict[str, Any] | None]:
    try:
        with tempfile.TemporaryDirectory(prefix="v31_preflight_") as temp:
            path = Path(temp) / "中文路径-编码检查.txt"
            text = "V31 UTF-8 中文路径读写\nSHA-256\n"
            path.write_text(text, encoding="utf-8", newline="\n")
            actual = path.read_text(encoding="utf-8")
            if actual != text:
                raise OSError("UTF-8 round-trip content mismatch")
    except OSError as exc:
        return (
            StepResult("FILESYSTEM-UTF8-CN", "BLOCK", f"UTF-8 Chinese path round-trip failed: {exc}"),
            {"code": "UTF8_PATH_RW_FAILED", "message": str(exc)},
        )
    return StepResult("FILESYSTEM-UTF8-CN", "PASS", "UTF-8 Chinese path read/write passed"), None


def _syntax_step(root: Path, targets: Sequence[str]) -> tuple[StepResult, dict[str, Any] | None]:
    files: list[Path] = []
    missing = []
    for target in targets:
        path = _resolve(root, target)
        if not path.exists():
            missing.append(target)
            continue
        if path.is_file():
            if path.suffix == ".py":
                files.append(path)
        else:
            files.extend(item for item in path.rglob("*.py") if "__pycache__" not in item.parts)
    if missing:
        return (
            StepResult("SCRIPTS-SYNTAX", "BLOCK", f"Syntax target missing: {', '.join(missing)}"),
            {"code": "SYNTAX_TARGET_MISSING", "message": f"Missing syntax target(s): {', '.join(missing)}"},
        )
    checked: list[str] = []
    refs: list[str] = []
    for path in sorted(set(files)):
        try:
            raw = path.read_bytes()
            source = raw.decode("utf-8-sig")
            compile(source, str(path), "exec")
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            return (
                StepResult(
                    "SCRIPTS-SYNTAX",
                    "BLOCK",
                    f"Python syntax check failed: {path}: {exc}",
                    [_ref(root, path)],
                    {"file": str(path), "error": f"{type(exc).__name__}: {exc}"},
                ),
                {"code": "PYTHON_SYNTAX_ERROR", "message": f"{path}: {exc}"},
            )
        checked.append(str(path))
        refs.append(_ref(root, path, _sha256(raw)))
    if not checked:
        return (
            StepResult("SCRIPTS-SYNTAX", "BLOCK", "No Python files found in syntax targets"),
            {"code": "NO_PYTHON_SCRIPTS", "message": "Syntax targets contain no Python files"},
        )
    return StepResult(
        "SCRIPTS-SYNTAX",
        "PASS",
        f"Compiled {len(checked)} Python files",
        refs,
        {"file_count": len(checked), "files": checked},
    ), None


def _test_entry_step(root: Path, test_entry: str) -> tuple[StepResult, dict[str, Any] | None]:
    path = _resolve(root, test_entry)
    if path.is_file():
        tests = [path] if path.suffix == ".py" else []
    elif path.is_dir():
        tests = sorted(path.rglob("test_*.py"))
    else:
        tests = []
    if not tests:
        return (
            StepResult("TEST-ENTRY", "BLOCK", f"No test entry found at {test_entry}", [_ref(root, path)]),
            {"code": "TEST_ENTRY_MISSING", "message": f"No test entry found at {test_entry}"},
        )
    return StepResult(
        "TEST-ENTRY",
        "PASS",
        f"Test entry available ({len(tests)} file(s))",
        [_ref(root, item) for item in tests],
        {"path": test_entry, "test_files": [str(item) for item in tests]},
    ), None


def _output_step(
    root: Path, output_dir: str, evidence_path: str
) -> tuple[StepResult, dict[str, Any] | None]:
    paths = [_resolve(root, output_dir), _resolve(root, evidence_path)]
    if paths[1].is_dir():
        return (
            StepResult("OUTPUT-WRITABLE", "BLOCK", f"Evidence path is a directory: {paths[1]}", [_ref(root, paths[1])]),
            {"code": "EVIDENCE_PATH_INVALID", "message": str(paths[1])},
        )
    directories = [paths[0], paths[1].parent]
    refs: list[str] = []
    for directory in dict.fromkeys(directories):
        probe: Path | None = None
        try:
            if directory.exists() and not directory.is_dir():
                raise NotADirectoryError(f"Output path is not a directory: {directory}")
            directory.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=directory, prefix=".preflight-", delete=False
            ) as handle:
                probe = Path(handle.name)
                handle.write("V31 输出目录写入检查\n")
                handle.flush()
                os.fsync(handle.fileno())
            if probe.read_text(encoding="utf-8") != "V31 输出目录写入检查\n":
                raise OSError("Output sentinel content mismatch")
        except OSError as exc:
            return (
                StepResult(
                    "OUTPUT-WRITABLE",
                    "BLOCK",
                    f"Output directory is not writable: {directory}: {exc}",
                    [_ref(root, directory)],
                ),
                {"code": "OUTPUT_NOT_WRITABLE", "message": str(exc)},
            )
        finally:
            if probe is not None:
                probe.unlink(missing_ok=True)
        refs.append(_ref(root, directory))
    return StepResult(
        "OUTPUT-WRITABLE",
        "PASS",
        "Output and evidence directories are writable",
        refs,
        {"output_dir": output_dir, "evidence_path": evidence_path},
    ), None


def _probe_excel(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(path)
    if os.name == "nt":
        import msvcrt

        fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        finally:
            os.close(fd)
    else:
        import fcntl

        fd = os.open(path, os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _excel_step(
    root: Path, excel_artifacts: Sequence[ArtifactSpec], sources: Sequence[ArtifactSpec]
) -> tuple[StepResult, dict[str, Any] | None]:
    specs = list(excel_artifacts)
    known = {item.path for item in specs}
    for item in sources:
        if Path(item.path).suffix.lower() in {".xlsx", ".xlsm", ".xls"} and item.path not in known:
            specs.append(item)
    if not specs:
        return StepResult("EXCEL-AVAILABILITY", "NOT_APPLICABLE", "No Excel artifact configured"), None
    checked: list[dict[str, Any]] = []
    refs: list[str] = []
    for item in specs:
        path = _resolve(root, item.path)
        try:
            _probe_excel(path)
        except OSError as exc:
            return (
                StepResult(
                    "EXCEL-AVAILABILITY",
                    "BLOCK",
                    f"Excel file is locked or unavailable: {item.path}: {exc}",
                    [_ref(root, path)],
                    {"path": item.path, "error": f"{type(exc).__name__}: {exc}"},
                ),
                {"code": "EXCEL_LOCKED_OR_UNAVAILABLE", "message": f"{item.path}: {exc}"},
            )
        refs.append(_ref(root, path))
        checked.append({"path": item.path})
    return StepResult(
        "EXCEL-AVAILABILITY", "PASS", f"Excel availability passed for {len(checked)} file(s)", refs, {"files": checked}
    ), None
def _decode_capture(raw: bytes, limit: int = 65536) -> tuple[str, bool]:
    clipped = raw[:limit]
    return clipped.decode("utf-8", errors="replace"), len(raw) > limit


def _test_command_step(root: Path, config: PreflightConfig) -> tuple[StepResult, dict[str, Any] | None]:
    if config.test_command is None:
        return StepResult("TESTS-EXECUTION", "NOT_APPLICABLE", "No test_command configured"), None
    assert config.test_command is not None
    started = time.monotonic()
    try:
        completed = subprocess.run(
            list(config.test_command),
            cwd=root,
            capture_output=True,
            check=False,
            timeout=config.test_timeout_seconds,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return (
            StepResult("TESTS-EXECUTION", "BLOCK", f"Test command failed to run: {exc}"),
            {"code": "TEST_COMMAND_FAILED", "message": str(exc)},
        )
    stdout_sha = _sha256(completed.stdout)
    stderr_sha = _sha256(completed.stderr)
    stdout, stdout_truncated = _decode_capture(completed.stdout)
    stderr, stderr_truncated = _decode_capture(completed.stderr)
    baseline = config.baseline_test
    data: dict[str, Any] = {
        "command": list(config.test_command),
        "exit_code": completed.returncode,
        "elapsed_ms": round((time.monotonic() - started) * 1000),
        "stdout_sha256": stdout_sha,
        "stderr_sha256": stderr_sha,
        "stdout": stdout,
        "stderr": stderr,
        "stdout_truncated": stdout_truncated,
        "stderr_truncated": stderr_truncated,
    }
    if completed.returncode == 0:
        return StepResult("TESTS-EXECUTION", "PASS", "Configured tests passed", [], data), None
    baseline_matches = (
        baseline is not None
        and baseline.exit_code == completed.returncode
        and baseline.stdout_sha256 == stdout_sha
        and baseline.stderr_sha256 == stderr_sha
    )
    if baseline_matches:
        data["failure_origin"] = "PREEXISTING_BASELINE"
        return (
            StepResult("TESTS-EXECUTION", "WARN", "Configured tests match an explicitly recorded pre-existing failure", [], data),
            None,
        )
    data["failure_origin"] = "CURRENT_OR_INTRODUCED"
    return (
        StepResult("TESTS-EXECUTION", "BLOCK", "Configured tests failed outside the recorded baseline", [], data),
        {
            "code": "TEST_FAILURE_CURRENT_OR_INTRODUCED",
            "message": f"Tests exited {completed.returncode}; output does not match recorded baseline",
        },
    )


def _finalize(
    config: PreflightConfig,
    steps: list[StepResult],
    failure_items: list[dict[str, Any]],
    started_at: str,
    started_monotonic: float,
    stopped_early: bool,
) -> PreflightResult:
    if any(step.status == "BLOCK" for step in steps):
        status = "BLOCK"
    elif any(step.status == "WARN" for step in steps):
        status = "WARN"
    else:
        status = "PASS"
    versions = [
        f"{artifact.path}={artifact.expected_version}"
        for artifact in (*config.rule_artifacts, *config.registry_manifests)
    ]
    rule_version = ",".join(versions) if versions else "UNSPECIFIED"
    # The fingerprint commits to frozen inputs and expectations, not timings,
    # test output, or other result data that would make it nondeterministic.
    fingerprint = _sha256(_canonical_bytes(config.to_dict()))
    completed_at = _utc_now()
    return PreflightResult(
        status=status,
        input_fingerprint=fingerprint,
        rule_version=rule_version,
        failure_items=failure_items,
        steps=steps,
        started_at=started_at,
        completed_at=completed_at,
        elapsed_ms=round((time.monotonic() - started_monotonic) * 1000),
        stopped_early=stopped_early,
    )


def run_preflight(config: PreflightConfig, repo_root: str | Path) -> PreflightResult:
    """Run ENV-001 in fail-fast order.

    Blocking in any step stops the run immediately. The function never writes
    Gate, manifest, audit, sign-off, or workbook artifacts.
    """
    root = Path(repo_root).resolve()
    started_at = _utc_now()
    started_monotonic = time.monotonic()
    steps: list[StepResult] = []
    failures: list[dict[str, Any]] = []

    if not root.is_dir():
        steps.append(StepResult("REPOSITORY-ROOT", "BLOCK", f"Repository root is not a directory: {root}", [_ref(root, root)]))
        failures.append({"code": "REPOSITORY_ROOT_INVALID", "message": str(root)})
        return _finalize(config, steps, failures, started_at, started_monotonic, True)

    initial_checks = [
        lambda: _runtime_step(config),
        lambda: _dependency_step(config),
        lambda: _encoding_step(root),
    ]
    initial_checks.extend(
        lambda artifact=artifact: _artifact_check(root, artifact)
        for artifact in config.source_artifacts
    )
    initial_checks.extend(
        lambda artifact=artifact: _artifact_check(root, artifact)
        for artifact in config.rule_artifacts
    )

    try:
        # Calls happen inside this loop so a BLOCK prevents later checks from
        # even being invoked. Building results eagerly would violate fail-fast.
        for check in initial_checks:
            step, failure = check()
            steps.append(step)
            if step.status == "BLOCK":
                if failure:
                    failures.append(failure)
                return _finalize(config, steps, failures, started_at, started_monotonic, True)

        for artifact in config.registry_manifests:
            step, failure = _artifact_check(root, artifact)
            steps.append(step)
            if step.status == "BLOCK":
                if failure:
                    failures.append(failure)
                return _finalize(config, steps, failures, started_at, started_monotonic, True)
            configured_manifest = _resolve(root, artifact.path)
            canonical_manifest = (root / MANIFEST_RELATIVE_PATH).resolve()
            if configured_manifest != canonical_manifest:
                steps.append(StepResult(
                    "REGISTRY-INHERITANCE",
                    "BLOCK",
                    f"Registry manifest must be {MANIFEST_RELATIVE_PATH.as_posix()}",
                    [_ref(root, configured_manifest)],
                ))
                failures.append({"code": "REGISTRY_MANIFEST_PATH_INVALID", "message": artifact.path})
                return _finalize(config, steps, failures, started_at, started_monotonic, True)
            try:
                # Validate the complete current V31 inventory first. The
                # inherited V30.1 pair is permitted only because it is
                # explicitly pinned by this V31 runtime manifest.
                current_assets = load_current_rule_assets(root)
                loaded = load_inherited_registries(root)
            except (RuntimeManifestError, RegistryLoadError, KeyError, json.JSONDecodeError, OSError) as exc:
                steps.append(StepResult("V31-RULE-ASSET-LOCK", "BLOCK", f"Current V31 rule asset validation failed: {exc}"))
                failures.append({"code": "V31_RULE_ASSET_LOCK_FAILED", "message": str(exc)})
                return _finalize(config, steps, failures, started_at, started_monotonic, True)

            loaded_data = {}
            refs = []
            for name, item in current_assets["registries"].items():
                raw = (root / item["source_path"]).read_bytes()
                digest = _sha256(raw)
                loaded_data[name] = {
                    "version": item["registry_version"],
                    "source_version": item["source_version"],
                    "status": item["status"],
                    "production_enabled": item["production_enabled"],
                    "sha256": digest,
                    "git_blob_sha": item["registry_hash"],
                    "source_path": item["source_path"],
                }
                refs.append(_ref(root, root / item["source_path"], digest))
            steps.append(StepResult(
                "V31-RULE-ASSET-LOCK",
                "PASS",
                f"Validated {len(loaded_data)} pinned current/inherited V31 rule assets",
                refs,
                {
                    "engine_version": current_assets["engine_version"],
                    "runtime_manifest": current_assets["manifest_path"],
                    "legacy_fallback_enabled": False,
                    "registries": loaded_data,
                },
            ))

        step, failure = _syntax_step(root, config.syntax_targets)
        steps.append(step)
        if step.status == "BLOCK":
            if failure:
                failures.append(failure)
            return _finalize(config, steps, failures, started_at, started_monotonic, True)

        step, failure = _test_entry_step(root, config.test_entry)
        steps.append(step)
        if step.status == "BLOCK":
            if failure:
                failures.append(failure)
            return _finalize(config, steps, failures, started_at, started_monotonic, True)

        step, failure = _output_step(root, config.output_dir, config.evidence_path)
        steps.append(step)
        if step.status == "BLOCK":
            if failure:
                failures.append(failure)
            return _finalize(config, steps, failures, started_at, started_monotonic, True)

        step, failure = _excel_step(root, config.excel_artifacts, config.source_artifacts)
        steps.append(step)
        if step.status == "BLOCK":
            if failure:
                failures.append(failure)
            return _finalize(config, steps, failures, started_at, started_monotonic, True)

        step, failure = _test_command_step(root, config)
        steps.append(step)
        if step.status == "BLOCK":
            if failure:
                failures.append(failure)
            return _finalize(config, steps, failures, started_at, started_monotonic, True)

    except Exception as exc:
        steps.append(StepResult(
            "PREFLIGHT-INTERNAL",
            "BLOCK",
            f"Unexpected preflight failure: {type(exc).__name__}: {exc}",
            data={"exception_type": type(exc).__name__, "exception": str(exc)},
        ))
        failures.append({"code": "PREFLIGHT_INTERNAL_ERROR", "message": str(exc)})
        return _finalize(config, steps, failures, started_at, started_monotonic, True)

    return _finalize(config, steps, failures, started_at, started_monotonic, False)
def write_evidence(result: PreflightResult, path: str | Path) -> Path:
    """Atomically persist the complete preflight evidence JSON."""
    destination = Path(path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(result.to_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, temp_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, destination)
    finally:
        temp_path.unlink(missing_ok=True)
    return destination


def _print_report(result: PreflightResult, evidence_path: Path | None, verbose: bool) -> None:
    print(f"V31 PREFLIGHT: {result.status}")
    print(f"check_id: {CHECK_ID}")
    print(
        "steps: "
        f"PASS={result.summary['pass']} WARN={result.summary['warn']} "
        f"BLOCK={result.summary['block']} N/A={result.summary['not_applicable']}"
    )
    if evidence_path is not None:
        print(f"evidence: {evidence_path}")
    for failure in result.failure_items:
        print(f"failure: {failure['code']}: {failure['message']}")
    if verbose:
        for step in result.steps:
            print(f"- {step.step_id}: {step.status}: {step.message}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the V31 ENV-001 preflight")
    parser.add_argument("--config", required=True, help="Preflight JSON contract")
    parser.add_argument("--repo-root", default=".", help="Repository root (default: current directory)")
    parser.add_argument("--evidence-json", help="Override full evidence output path")
    parser.add_argument("--verbose", action="store_true", help="Print every internal preflight step")
    args = parser.parse_args(argv)

    root = Path(args.repo_root).resolve()
    config_path = _resolve(root, args.config)
    try:
        raw = config_path.read_text(encoding="utf-8")
        mapping = json.loads(raw)
        config = PreflightConfig.from_mapping(mapping)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, PreflightConfigError) as exc:
        print("V31 PREFLIGHT: BLOCK")
        print(f"failure: CONFIG_INVALID: {exc}")
        return 2

    result = run_preflight(config, root)
    evidence_target = _resolve(root, args.evidence_json or config.evidence_path)
    evidence_path: Path | None
    try:
        evidence_path = write_evidence(result, evidence_target)
    except OSError as exc:
        evidence_path = None
        print(f"evidence write failed: {exc}", file=sys.stderr)
    _print_report(result, evidence_path, args.verbose)
    return 0 if result.status in {"PASS", "WARN"} else 2


if __name__ == "__main__":
    raise SystemExit(main())