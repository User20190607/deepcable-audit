"""V30.1 release entrypoint with mandatory Iterative Agent Loop v1.0."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from typing import Any
from v30core.compat import beta2_engine_snapshot as core
from v30core.validation.rule_coverage import evaluate_rule_coverage
from v30core.validation.independent_validator import validate_prefixes_independently, validate_required_structure
from v30core.validation.reverse_audit import reverse_audit
from v30core.validation.voltage_matrix import validate_voltage_matrix
from v30core.validation.voltage_independent_validator import validate_voltage_completeness_independently
from v30core.validation.runtime_alignment import audit_runtime_alignment
from v30core.validation.golden_dataset_audit import audit_golden_dataset
from v30core.validation.auxiliary_section_validator import validate_auxiliary_sections
from v30core.validation.auxiliary_section_independent_validator import audit_auxiliary_sections_independently
from v30core.validation.twisted_pair_independent_validator import audit_four_core_twisted_pairs_independently
from v30core.validation.transformation_separation_validator import validate_model_quantity_separation
from v30core.validation.quantity_evidence_validator import validate_quantity_evidence
from v30core.validation.quantity_evidence_independent_validator import audit_quantity_evidence_independently
from v30core.validation.conductor_nominal_size_validator import validate_conductor_nominal_sizes
from v30core.validation.auxiliary_core_sizing_validator import validate_auxiliary_core_sizing
from v30core.validation.size_registry_independent_validator import audit_nominal_sizes_independently, audit_auxiliary_pairings_independently
from v30core.iterative_agent_loop import run_iterative_loop, LoopConfig, Executor
from v30core.mappings import build_hold_decision_table, resolve_project_mappings

def _audit_inputs(result: dict[str, Any]):
    source = [{"row_id":r["row_id"],"model":r["raw_model"],"quantity":r["quantity"]} for r in result["source_rows"]]
    output = [{"model":g["model"],"quantity":g["quantity"],"source_row_ids":[x["row_id"] for x in g["source_rows"]]} for g in result["aggregated_rows"]]
    return source, output

def _validation_findings(result):
    source, output = _audit_inputs(result)
    findings = []
    registry_alignment = audit_runtime_alignment()
    golden_audit = audit_golden_dataset()
    if golden_audit["status"] != "PASS":
        findings.append({"code":"GOLDEN_DATASET_AUDIT_BLOCK","severity":"BLOCK","details":golden_audit})
    if registry_alignment["status"] != "PASS":
        findings.append({"code":"RULE_REGISTRY_ALIGNMENT_BLOCK","severity":"BLOCK","details":registry_alignment})
    core_gate = result["release_gate"]
    if core_gate["status"] not in {"RELEASED","RELEASED_WITH_WARNINGS"}:
        findings.append({"code":"CORE_RELEASE_GATE_BLOCK","severity":"BLOCK","details":core_gate})
    coverage = evaluate_rule_coverage(source, result["aggregated_rows"])
    if coverage["status"] != "PASS": findings.append({"code":"RULE_COVERAGE_BLOCK","severity":"BLOCK","details":coverage})
    findings.extend(validate_prefixes_independently(source, result["aggregated_rows"]))
    findings.extend(validate_voltage_matrix(result["aggregated_rows"], source_rows=result["source_rows"], project_overrides=result.get("voltage_overrides", []))["findings"])
    findings.extend(validate_voltage_completeness_independently(result["aggregated_rows"], source_rows=result["source_rows"], project_overrides=result.get("voltage_overrides", [])))
    auxiliary = validate_auxiliary_sections(result["aggregated_rows"], role_overrides=result.get("auxiliary_role_overrides", []))
    auxiliary_independent = audit_auxiliary_sections_independently(result["aggregated_rows"], role_overrides=result.get("auxiliary_role_overrides", []))
    twisted_pair_independent = audit_four_core_twisted_pairs_independently(result["source_rows"], result["aggregated_rows"])
    separation_findings = validate_model_quantity_separation(result["source_rows"], result["aggregated_rows"])
    findings.extend(separation_findings)
    quantity_evidence_findings = validate_quantity_evidence(result["source_rows"], result["aggregated_rows"])
    quantity_evidence_independent = audit_quantity_evidence_independently(result["source_rows"], result["aggregated_rows"])
    findings.extend(quantity_evidence_findings)
    findings.extend(quantity_evidence_independent)
    findings.extend(twisted_pair_independent)
    nominal_sizes = validate_conductor_nominal_sizes(result["aggregated_rows"])
    auxiliary_sizing_reference = validate_auxiliary_core_sizing(result["aggregated_rows"])
    findings.extend(nominal_sizes["findings"])
    nominal_independent = audit_nominal_sizes_independently(result["aggregated_rows"])
    auxiliary_sizing_independent = audit_auxiliary_pairings_independently(result["aggregated_rows"])
    findings.extend(nominal_independent)
    findings.extend(x for x in auxiliary_sizing_reference["findings"] if x.get("severity") in {"BLOCK", "HOLD"})
    findings.extend(x for x in auxiliary_sizing_independent if x.get("severity") in {"BLOCK", "HOLD"})
    # Common auxiliary-core pairings are advisory only; never block release.
    # WARN remains visible in the audit report but does not block release.
    findings.extend(x for x in auxiliary["findings"] if x.get("severity") in {"BLOCK", "HOLD"})
    findings.extend(x for x in auxiliary_independent if x.get("severity") in {"BLOCK", "HOLD"})
    for group in result["aggregated_rows"]: findings.extend(validate_required_structure(group["model"]))
    reverse = reverse_audit(source, output)
    if reverse["status"] != "PASS": findings.extend(reverse["findings"])
    return findings

def _regression_smoke(_result):
    source = [{"row_id":"R1","model":"RYY2×1.0","quantity":"1"}]
    bad = [{"model":"RYY-300/500V 2×1.0","source_row_ids":["R1"],"quantity":"1"}]
    good = [{"model":"WDZ-RYY-300/500V 2×1.0","source_row_ids":["R1"],"quantity":"1"}]
    bad_blocked = evaluate_rule_coverage(source,bad)["status"] == "BLOCK" and bool(validate_prefixes_independently(source,bad))
    good_passed = evaluate_rule_coverage(source,good)["status"] == "PASS" and not validate_prefixes_independently(source,good) and reverse_audit(source,good)["status"] == "PASS"
    return [{"case_id":"REG-PREFIX-001-BAD","status":"PASS" if bad_blocked else "FAIL"},
            {"case_id":"REG-PREFIX-001-GOOD","status":"PASS" if good_passed else "FAIL"}]

def run_pipeline(payload: dict[str, Any]) -> dict[str, Any]:
    rows_copy = [dict(r) for r in payload.get("rows", [])]
    effective_mappings = resolve_project_mappings(
        payload.get("project_mappings"),
        payload.get("mapping_presets"),
        rows=rows_copy,
    )
    effective_payload = {**payload, "rows": rows_copy, "project_mappings": effective_mappings} if (effective_mappings != payload.get("project_mappings") or payload.get("mapping_presets")) else payload
    result = Executor().execute(lambda: core.run_pipeline(effective_payload))
    result["voltage_overrides"] = payload.get("voltage_overrides", [])
    result["auxiliary_role_overrides"] = payload.get("auxiliary_role_overrides", [])
    result["hold_decision_table"] = build_hold_decision_table(result["source_rows"])
    loop = run_iterative_loop(result, [("mandatory_release_validators", _validation_findings)], _regression_smoke,
                              LoopConfig(max_iterations=4,max_no_improvement_rounds=2))
    status = loop.status
    result["iterative_loop"] = {"iteration_id":loop.state.iteration_id,
        "iteration_count":loop.state.iteration,"passed_checks":loop.state.passed_checks,
        "failed_checks":loop.state.failed_checks,"unresolved_issues":loop.state.unresolved_issues,
        "applied_patches":loop.state.applied_patches,"regression_results":loop.state.regression_results,
        "release_status":status,"trace":loop.trace}
    result["draft_tsv5"] = result["tsv5"]
    result["tsv5"] = result["draft_tsv5"] if status == "RELEASED" else None
    result["release_gate"] = {**result["release_gate"],"status":status,
        "errors":[x.get("code","UNKNOWN") for x in loop.state.unresolved_issues],
        "engine_version":"30.1","loop_version":"1.0"}
    source, output = _audit_inputs(result)
    coverage = evaluate_rule_coverage(source, result["aggregated_rows"])
    independent = validate_prefixes_independently(source, result["aggregated_rows"])
    reverse = reverse_audit(source, output)
    voltage = validate_voltage_matrix(result["aggregated_rows"], source_rows=result["source_rows"], project_overrides=result.get("voltage_overrides", []))
    voltage_independent = validate_voltage_completeness_independently(result["aggregated_rows"], source_rows=result["source_rows"], project_overrides=result.get("voltage_overrides", []))
    auxiliary = validate_auxiliary_sections(result["aggregated_rows"], role_overrides=result.get("auxiliary_role_overrides", []))
    auxiliary_independent = audit_auxiliary_sections_independently(result["aggregated_rows"], role_overrides=result.get("auxiliary_role_overrides", []))
    twisted_pair_independent = audit_four_core_twisted_pairs_independently(result["source_rows"], result["aggregated_rows"])
    separation_findings = validate_model_quantity_separation(result["source_rows"], result["aggregated_rows"])
    quantity_evidence_findings = validate_quantity_evidence(result["source_rows"], result["aggregated_rows"])
    quantity_evidence_independent = audit_quantity_evidence_independently(result["source_rows"], result["aggregated_rows"])
    nominal_sizes = validate_conductor_nominal_sizes(result["aggregated_rows"])
    auxiliary_sizing_reference = validate_auxiliary_core_sizing(result["aggregated_rows"])
    nominal_independent = audit_nominal_sizes_independently(result["aggregated_rows"])
    auxiliary_sizing_independent = audit_auxiliary_pairings_independently(result["aggregated_rows"])
    registry_alignment = audit_runtime_alignment()
    golden_audit = audit_golden_dataset()
    result["validation"] = {"status":"PASS" if status == "RELEASED" else status,
        "voltage_matrix":voltage,"voltage_independent_findings":voltage_independent,"auxiliary_section_audit":auxiliary,"auxiliary_section_independent_findings":auxiliary_independent,"twisted_pair_independent_findings":twisted_pair_independent,"model_quantity_separation_findings":separation_findings,"quantity_evidence_findings":quantity_evidence_findings,"quantity_evidence_independent_findings":quantity_evidence_independent,"conductor_nominal_size_audit":nominal_sizes,"conductor_nominal_size_independent_findings":nominal_independent,"auxiliary_core_sizing_reference":auxiliary_sizing_reference,"auxiliary_core_sizing_independent_findings":auxiliary_sizing_independent,"rule_registry_alignment":registry_alignment,"golden_dataset_audit":golden_audit,
        "rule_coverage":coverage,"independent_findings":independent,"reverse_audit":reverse,
        "findings":loop.state.unresolved_issues,"regression_results":loop.state.regression_results}
    return result

def main() -> int:
    ap=argparse.ArgumentParser(description="V30.1 iterative gated cable-list pipeline")
    ap.add_argument("--input",required=True); ap.add_argument("--output"); ap.add_argument("--audit")
    ap.add_argument("--mappings",help="Optional project_mappings JSON file")
    ap.add_argument("--preset",action="append",default=[],help="Reusable mapping preset name (repeatable)")
    ap.add_argument("--hold-template",help="Optional path to write deduplicated HOLD mapping template JSON")
    args=ap.parse_args(); payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
    if args.mappings:
        raw_map=json.loads(Path(args.mappings).read_text(encoding="utf-8"))
        extra=raw_map.get("project_mappings",raw_map) if isinstance(raw_map,dict) else raw_map
        payload={**payload,"project_mappings":[*payload.get("project_mappings",[]),*extra]}
    if args.preset:
        payload={**payload,"mapping_presets":[*payload.get("mapping_presets",[]),*args.preset]}
    result=run_pipeline(payload)
    if args.audit: Path(args.audit).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    if args.hold_template:
        Path(args.hold_template).write_text(json.dumps(result["hold_decision_table"],ensure_ascii=False,indent=2),encoding="utf-8")
    gate=result["release_gate"]
    if gate["status"]=="RELEASED":
        if args.output: Path(args.output).write_text(result["tsv5"]+"\\n",encoding="utf-8")
        else: print(result["tsv5"])
        print(f"[V30.1] RELEASED | iterations={result['iterative_loop']['iteration_count']}",file=sys.stderr); return 0
    print(f"[V30.1] {gate['status']} — no release TSV emitted",file=sys.stderr)
    for f in result["validation"]["findings"]: print(f"[BLOCK] {f.get('code')}",file=sys.stderr)
    return 2

if __name__=="__main__": raise SystemExit(main())
