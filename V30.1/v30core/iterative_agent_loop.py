"""Iterative Agent Loop v1.0 for the V30.1 release workflow.

Provider-neutral role boundaries. Deterministic validation is authoritative;
refinement requires explicit allow-listed patches with authorization evidence.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable
import copy, hashlib, json

@dataclass
class LoopState:
    iteration_id: str
    current_result: dict[str, Any]
    passed_checks: list[str] = field(default_factory=list)
    failed_checks: list[str] = field(default_factory=list)
    unresolved_issues: list[dict[str, Any]] = field(default_factory=list)
    applied_patches: list[dict[str, Any]] = field(default_factory=list)
    regression_results: list[dict[str, Any]] = field(default_factory=list)
    release_status: str = "IN_PROGRESS"
    iteration: int = 0
    no_improvement_rounds: int = 0
    def to_dict(self): return copy.deepcopy(asdict(self))

@dataclass
class LoopConfig:
    max_iterations: int = 4
    max_no_improvement_rounds: int = 2

@dataclass
class LoopOutcome:
    state: LoopState
    trace: list[dict[str, Any]]
    status: str

def _event(i, phase, role, details):
    return {"iteration": i, "phase": phase, "role": role,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "details": copy.deepcopy(details)}

class Planner:
    def plan(self, findings):
        return {"next": "REFINE" if findings else "AUDIT",
                "finding_codes": [x.get("code") for x in findings]}

class Executor:
    def execute(self, task):
        result = task()
        if not isinstance(result, dict): raise TypeError("Executor task must return dict")
        return result

class Evaluator:
    def evaluate(self, result, validators):
        passed, failed, findings = [], [], []
        for name, validator in validators:
            current = validator(result)
            if current:
                failed.append(name)
                for item in current:
                    finding = dict(item); finding.setdefault("validator", name); findings.append(finding)
            else: passed.append(name)
        return passed, failed, findings

class Critic:
    def classify(self, findings):
        out = []
        for item in findings:
            f = dict(item); f.setdefault("severity", "HOLD")
            f.setdefault("failure_class", "EVIDENCE_GAP" if "MISSING" in str(f.get("code")) else "RULE_OR_DATA_ERROR")
            out.append(f)
        return out

class Refiner:
    ALLOWED_PATHS = {"reviewed_metadata"}
    def refine(self, result, findings):
        revised, patches = copy.deepcopy(result), []
        for finding in findings:
            patch = finding.get("authorized_patch")
            if not isinstance(patch, dict) or patch.get("path") not in self.ALLOWED_PATHS: continue
            if not patch.get("authorization_ref"): continue
            if revised.get(patch["path"]) != patch.get("before"): continue
            revised[patch["path"]] = patch.get("after")
            patches.append({"finding": finding.get("code"), **patch})
        return revised, patches

class Auditor:
    def audit(self, original, result):
        findings = []
        if original["source_fingerprint"] != result.get("source_fingerprint"): findings.append({"code":"SOURCE_FINGERPRINT_CHANGED","severity":"BLOCK"})
        if original["source_row_ids"] != result.get("source_row_ids"): findings.append({"code":"SOURCE_LINEAGE_CHANGED","severity":"BLOCK"})
        return findings

class Gatekeeper:
    def decide(self, findings, audit_findings, regressions):
        if findings or audit_findings: return "BLOCKED"
        if not regressions or any(x.get("status") != "PASS" for x in regressions): return "HOLD"
        return "RELEASED"

def run_iterative_loop(initial_result, validators, regression_runner, config=None):
    config = config or LoopConfig()
    result = copy.deepcopy(initial_result)
    fingerprint = hashlib.sha256(json.dumps(result.get("source_rows", []), ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode()).hexdigest()
    source_ids = [str(x.get("row_id")) for x in result.get("source_rows", [])]
    original = {"source_fingerprint": fingerprint, "source_row_ids": source_ids}
    result["source_fingerprint"], result["source_row_ids"] = fingerprint, source_ids
    state = LoopState("V30.1-" + fingerprint[:12], result)
    trace = []; planner = Planner(); evaluator = Evaluator(); critic = Critic(); refiner = Refiner(); auditor = Auditor(); gatekeeper = Gatekeeper()
    for iteration in range(1, config.max_iterations + 1):
        state.iteration = iteration
        passed, failed, findings = evaluator.evaluate(result, validators)
        findings = critic.classify(findings)
        state.passed_checks, state.failed_checks, state.unresolved_issues = passed, failed, findings
        trace.append(_event(iteration, "VALIDATE", "Evaluator", {"passed":passed,"failed":failed,"finding_codes":[x.get("code") for x in findings]}))
        plan = planner.plan(findings); trace.append(_event(iteration, "PLAN", "Planner", plan))
        patches = []
        if findings:
            revised, patches = refiner.refine(result, findings)
            trace.append(_event(iteration, "REFINE", "Refiner", {"applied_patches":patches}))
            if patches: result = revised; state.applied_patches.extend(patches); state.no_improvement_rounds = 0
            else: state.no_improvement_rounds += 1
        else: state.no_improvement_rounds = 0
        audit_findings = auditor.audit(original, result)
        trace.append(_event(iteration, "REVERSE_AUDIT", "Auditor", {"findings":audit_findings}))
        regressions = regression_runner(result); state.regression_results = regressions
        trace.append(_event(iteration, "REGRESSION", "Evaluator", {"results":regressions}))
        if patches: continue
        status = gatekeeper.decide(findings, audit_findings, regressions)
        state.release_status = status; state.current_result = result
        state.unresolved_issues = findings + audit_findings
        if status == "RELEASED": return LoopOutcome(state, trace, status)
        if state.no_improvement_rounds >= config.max_no_improvement_rounds: return LoopOutcome(state, trace, status)
    state.release_status = "HOLD"; state.current_result = result
    return LoopOutcome(state, trace, "HOLD")
