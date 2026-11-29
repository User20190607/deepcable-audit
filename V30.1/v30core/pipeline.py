"""V30.1 production entrypoint: deterministic core plus mandatory release gates.

The beta2 snapshot remains immutable. This wrapper calls its processing core,
then applies P0-C gates before exposing a releasable TSV-5 artifact.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from typing import Any

from v30core.compat import beta2_engine_snapshot as core
from v30core.validation.rule_coverage import evaluate_rule_coverage
from v30core.validation.independent_validator import (
    validate_prefixes_independently, validate_required_structure,
)
from v30core.validation.reverse_audit import reverse_audit


def _audit_inputs(result: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    source = []
    for row in result["source_rows"]:
        source.append({
            "row_id": row["row_id"],
            "model": row["raw_model"],
            "quantity": row["quantity"],
        })
    output = []
    for group in result["aggregated_rows"]:
        output.append({
            "model": group["model"],
            "quantity": group["quantity"],
            "source_row_ids": [x["row_id"] for x in group["source_rows"]],
        })
    return source, output


def run_pipeline(payload: dict[str, Any]) -> dict[str, Any]:
    result = core.run_pipeline(payload)
    source, output = _audit_inputs(result)

    coverage = evaluate_rule_coverage(source, result["aggregated_rows"])
    independent_findings = validate_prefixes_independently(
        source, result["aggregated_rows"]
    )
    for group in result["aggregated_rows"]:
        independent_findings.extend(validate_required_structure(group["model"]))
    reverse = reverse_audit(source, output)

    gate_findings = []
    if coverage["status"] != "PASS":
        gate_findings.append({
            "code": "RULE_COVERAGE_BLOCK",
            "severity": "BLOCK",
            "details": coverage,
        })
    gate_findings.extend(independent_findings)
    if reverse["status"] != "PASS":
        gate_findings.extend(reverse["findings"])

    core_gate = result["release_gate"]
    if core_gate["status"] not in {"RELEASED", "RELEASED_WITH_WARNINGS"}:
        gate_findings.append({
            "code": "CORE_RELEASE_GATE_BLOCK",
            "severity": "BLOCK",
            "details": core_gate,
        })

    release_status = "BLOCKED" if gate_findings else "RELEASED"
    result["validation"] = {
        "status": "PASS" if not gate_findings else "BLOCK",
        "rule_coverage": coverage,
        "independent_findings": independent_findings,
        "reverse_audit": reverse,
        "findings": gate_findings,
        "gate_order": [
            "core_release_gate", "rule_coverage_matrix",
            "independent_validator", "reverse_audit",
        ],
    }
    result["release_gate"] = {
        "status": release_status,
        "errors": [x["code"] for x in gate_findings],
        "source_row_count": core_gate["source_row_count"],
        "aggregated_row_count": core_gate["aggregated_row_count"],
        "source_quantity_by_unit": core_gate["source_quantity_by_unit"],
        "aggregated_quantity_by_unit": core_gate["aggregated_quantity_by_unit"],
        "engine_version": "30.1",
    }
    # Never expose a blocked TSV as a release artifact.
    result["draft_tsv5"] = result.pop("tsv5")
    result["tsv5"] = result["draft_tsv5"] if release_status == "RELEASED" else None
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="V30.1 gated cable-list pipeline")
    ap.add_argument("--input", required=True, help="Input JSON")
    ap.add_argument("--output", help="Released TSV-5 path; written only on PASS")
    ap.add_argument("--audit", help="Full audit JSON path")
    args = ap.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    result = run_pipeline(payload)
    if args.audit:
        Path(args.audit).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    gate = result["release_gate"]
    if gate["status"] == "RELEASED":
        if args.output:
            Path(args.output).write_text(result["tsv5"] + "\n", encoding="utf-8")
        else:
            print(result["tsv5"])
        print(f"[V30.1] RELEASED | source={gate['source_row_count']} | grouped={gate['aggregated_row_count']}", file=sys.stderr)
        return 0

    print("[V30.1] BLOCKED — no release TSV emitted", file=sys.stderr)
    for finding in result["validation"]["findings"]:
        print(f"[BLOCK] {finding['code']}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
