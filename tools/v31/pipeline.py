"""V31 end-to-end deterministic cable-list execution.

The runtime is deliberately fail-closed: it loads only the pinned V31 manifest,
executes active prefix and voltage rules, validates nominal sections, preserves
units/quantities, aggregates only identical canonical keys, independently
reconciles serialized output, and emits TSV only when every release gate passes.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from tools.v31.current_rule_assets import load_current_rule_assets
from tools.v31.inherited_registry_loader import load_inherited_registries, validate_auxiliary_cable
from tools.v31.twisted_pair_validator import apply_twisted_pair, validate_ryjsp
from tools.v31.byj_circuit_validator import expand_byj_circuit
from tools.v31.composite_cable_to_single_core import expand_composite_cable_to_single_cores
from tools.v31.color_phase_validator import validate_color_phase, validate_color_segments, allocate_phase_roles
from tools.v31.provenance import validate_authorized_patch, build_row_provenance, canonical_fingerprint
from tools.v31.independent_quality_audit import audit_source_fields, audit_control_identities, audit_twisted_pair, audit_byj_expansion, audit_composite_cable_to_single_core
from tools.v31.execution_rule_assets import load_execution_rule_assets
from tools.v31.rule_freeze import read_decision_log
from tools.v31.color_quantity_aggregator import aggregate_colour_quantities

VOLTAGE_RE = re.compile(r"(?<![A-Z0-9])(?:750V|DC\d+(?:/\d+)?V|\d+(?:\.\d+)?/\d+(?:\.\d+)?k?V|\d+/\d+V)", re.I)
# A unitless U0/U field needs separators on both sides. The slash in KVVP2/22
# belongs to the product token and must never match this expression.
BARE_VOLTAGE_RE = re.compile(r"(?<=[\s-])(\d+(?:\.\d+)?/\d+(?:\.\d+)?)(?=[\s-]|$)")
# Explicit XLPE power-cable ratings, U0/U only (GB/T 12706.2 and .3).
MEDIUM_VOLTAGES = {
    "3.6/6kV", "6/6kV", "6/10kV", "8.7/10kV", "8.7/15kV",
    "12/20kV", "18/20kV", "18/30kV", "21/35kV", "26/35kV",
}
SIZE_RE = re.compile(r"(?P<count>\d+(?:\.\d+)?)\s*[×xX*]\s*(?P<size>\d+(?:\.\d+)?)")
PAIR_RE = re.compile(r"(?P<count>\d+)\s*[×xX*]\s*[23]\s*[×xX*]\s*(?P<size>\d+(?:\.\d+)?)")
SUPPORTED_UNITS = {"m", "米", "M", "PCS", "pcs", "卷", "根", "套", "个"}

class PipelineError(RuntimeError):
    pass

def _decimal(value: Any) -> Decimal:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise PipelineError(f"invalid Decimal quantity/section: {value!r}") from exc
    if not number.is_finite():
        raise PipelineError(f"non-finite Decimal value: {value!r}")
    return number

def _normalise_voltage(value: str) -> str:
    value = re.sub(r"\s+", "", value).upper()
    if value.startswith("DC"):
        return "DC" + value[2:].replace("V", "") + "V"
    if value.endswith("KV"):
        return value[:-2] + "kV"
    return value

def _active_prefix_rules(registry: dict[str, Any]) -> list[dict[str, Any]]:
    return [x for x in registry.get("rules", []) if x.get("status") == "ACTIVE"]

def _apply_prefix_mapping(model: str, rules: list[dict[str, Any]]) -> tuple[str, list[str]]:
    value = model.strip().replace("＊", "*")
    trace: list[str] = []
    # Exact product-family rules are evaluated before generic prefix aliases.
    ordered = sorted(rules, key=lambda x: len(str(x.get("source_model_prefix", x.get("source_prefix", "")))), reverse=True)
    for rule in ordered:
        source = rule.get("source_model_prefix")
        target = rule.get("canonical_model_prefix")
        if source and target and value.startswith(source + "-"):
            value = target + value[len(source):]
            trace.append(str(rule["rule_id"]))
            break
        source = rule.get("source_prefix")
        target = rule.get("canonical_prefix")
        if source and target and value.startswith(source + "-"):
            value = target + value[len(source):]
            trace.append(str(rule["rule_id"]))
            break
    return value, trace

def _product_index(master, voltage_rules):
    """Bind a spelling to one identity, voltage rule and optional common-size profile."""
    if master.get("runtime_binding_version") != "1.0.0":
        raise PipelineError("unsupported product binding version")
    voltage = {rule["condition"]["family"]: rule for rule in voltage_rules}
    if len(voltage) != len(voltage_rules):
        raise PipelineError("ambiguous voltage family")
    profiles = {}
    for profile in master["specification_profiles"]:
        for code in profile["model_codes"]:
            if code in profiles:
                raise PipelineError(f"ambiguous specification profile: {code}")
            profiles[code] = profile
    unprofiled = set(master["specification_matrix_metadata"]["unprofiled_control_codes"])
    matrices = defaultdict(dict)
    for key, matrix in master["product_matrices"].items():
        if (matrix["core_policy"] not in {"WARN", "HOLD"} or not matrix["source"]
                or matrix["policy"] not in {"WARN", "HOLD"} or not matrix["voltages"]
                or not matrix["models"]):
            raise PipelineError(f"invalid product matrix: {key}")
        if not set(matrix.get("explicit_alternatives", [])) <= matrix["voltages"].keys():
            raise PipelineError(f"unbound voltage alternative: {key}")
        if not set(matrix.get("group_widths", [])) <= {2, 3}:
            raise PipelineError(f"invalid group width: {key}")
        for code in matrix["models"]:
            for level, bands in matrix["voltages"].items():
                if level in matrices[code] or not bands:
                    raise PipelineError(f"invalid or duplicate matrix: {code} {level}")
                for band in bands:
                    if ("sizes" in band) == ("section_mm2" in band) or (
                            "section_mm2" in band and len(band["section_mm2"]) != 2):
                        raise PipelineError(f"invalid size domain: {key}")
                    if "width" in band and band["width"] not in matrix.get("group_widths", []):
                        raise PipelineError(f"invalid band width: {key}")
                    low, high = band["cores"]
                    sizes = band.get("sizes") or band.get("section_mm2")
                    if not 1 <= low <= high or not sizes or min(sizes) <= 0 or sizes != sorted(sizes):
                        raise PipelineError(f"invalid band: {key}")
                matrices[code][level] = (key, matrix)
    products = {}
    ids = set()
    for record in master["records"] + master["compatibility_records"]:
        code = record["base_code"]
        if record["family_id"] in ids:
            raise PipelineError(f"duplicate product identity: {code}")
        ids.add(record["family_id"])
        binding = record["runtime"]
        family = binding["voltage_family"]
        if record["category"] == "control_cable" and code not in profiles and code not in unprofiled:
            raise PipelineError(f"missing common size profile: {code}")
        if binding["spec_check"] in {"POWER", "CONTROL"} and binding["spec_check"] != family:
            raise PipelineError(f"inconsistent product binding: {code}")
        if family is not None and family not in voltage:
            raise PipelineError(f"unknown voltage binding: {code}")
        if binding["spec_check"] not in {"CONTROL", "POWER", "NOMINAL"}:
            raise PipelineError(f"unknown specification check: {code}")
        if binding["material_check"] not in {"PVC", "REVIEW", "LOW_SMOKE_CANDIDATE"}:
            raise PipelineError(f"unknown material check: {code}")
        product = {**record, "rule": voltage.get(family), "profile": profiles.pop(code, None)}
        product["matrices"] = matrices.pop(code, {})
        kind = product["rule"]["condition"]["kind"] if product["rule"] else None
        if kind in {"SECTION", "RV_SECTION"}:
            expected = {"300/500V", "450/750V"}
        elif kind == "FIXED":
            expected = {product["rule"]["constraint"]["expected"]}
        elif kind == "POWER":
            expected = {"0.6/1kV"}
        elif kind == "NONE":
            expected = {"N/A"}
        else:
            raise PipelineError(f"no matrix voltage rule: {code}")
        if binding["allow_explicit_mv"]:
            expected.update(MEDIUM_VOLTAGES)
        for _, matrix in product["matrices"].values():
            expected.update(matrix.get("explicit_alternatives", []))
        for level, (_, matrix) in product["matrices"].items():
            if (level == "N/A") != (matrix.get("unit") == "AWG"):
                raise PipelineError(f"matrix unit mismatch: {code}")
            for width in matrix.get("group_widths", []):
                if not any(b.get("width", width) == width for b in matrix["voltages"][level]):
                    raise PipelineError(f"missing group band: {code}")
        if expected != product["matrices"].keys():
            raise PipelineError(f"incomplete voltage matrix: {code}")
        for spelling in (code, *record.get("input_aliases", [])):
            if not spelling or spelling in products:
                raise PipelineError(f"ambiguous product spelling: {spelling}")
            products[spelling] = product
    if matrices:
        raise PipelineError(f"unbound matrix: {sorted(matrices)}")
    if profiles:
        raise PipelineError(f"unbound specification codes: {sorted(profiles)}")
    return dict(sorted(products.items(), key=lambda item: len(item[0]), reverse=True))


def _extract_family_and_remainder(model, products, prefixes):
    value = model.strip()
    value = BARE_VOLTAGE_RE.sub(r"\1kV", value)
    if len(VOLTAGE_RE.findall(value)) > 1:
        raise PipelineError(f"multiple voltage fields: {model}")
    vm = VOLTAGE_RE.search(value)
    explicit_voltage = _normalise_voltage(vm.group(0)) if vm else None
    without_voltage = VOLTAGE_RE.sub("", value).strip(" -")
    compact = re.sub(r"\s*-\s*", "-", without_voltage).replace("＊", "*").replace("X", "×").replace("x", "×")
    # Prefix and product code are separate. Do not delete B1/B2 or combustion grades.
    prefix = ""
    rest = compact
    for candidate in prefixes:
        if rest.startswith(candidate + "-"):
            prefix = candidate + "-"
            rest = rest[len(candidate) + 1:]
            break
    rest = re.sub(r"^(?:B1|B2)-", "", rest)
    for spelling, product in products.items():
        # Prefer an exact compound identity such as N-RVS over prefix stripping.
        compound = bool(prefix and spelling.startswith(prefix))
        body = compact if compound else rest
        if not body.startswith(spelling):
            continue
        remainder = body[len(spelling):]
        if remainder and not re.match(r"[-\s\d]", remainder):
            continue
        spec = re.sub(r"\s+", "", remainder.lstrip("- "))
        if product["runtime"]["spec_check"] == "CONTROL":
            if remainder and re.match(r"\d", remainder) and not re.match(r"\d+×", remainder):
                continue
            if not re.fullmatch(r"(?:B[12]-+)?\d+×\d+(?:\.\d+)?", spec, re.I):
                raise PipelineError(f"unresolved control cable designation or specification: {model}")
        head = ("" if compound else prefix) + product["base_code"]
        return product, head, spec, explicit_voltage
    return None, prefix + rest, "", explicit_voltage


def _check_matrix(product, voltage, spec, sections):
    level = voltage or "N/A"
    key, matrix = product["matrices"][level]
    trace = dict(rule_id="PRODUCT-MATRIX", voltage=voltage, spec=spec, product_id=product["family_id"],
                 matrix_id=key, source=matrix["source"], policy=matrix["policy"],
                 unit=matrix.get("unit", "mm²"), source_url=matrix.get("url"))
    widths = matrix.get("group_widths")
    if widths:
        parts = spec.removesuffix("AWG").split("×")
        if len(parts) == 2 and parts[0] == "2" and matrix.get("accept_two_core"):
            parts.insert(0, "1")
        if len(parts) != 3 or "+" in spec or int(parts[1]) not in widths:
            raise PipelineError(f"MATRIX_GROUP_STRUCTURE: {key} {spec}")
        count, width = map(int, parts[:2])
        trace.update(groups=count, width=width, cores=count * width)
    else:
        composite = product["runtime"]["spec_check"] == "POWER" or matrix.get("allow_composite")
        if any(term.count("×") > 1 for term in spec.split("+")) or ("+" in spec and not composite):
            raise PipelineError(f"MATRIX_STRUCTURE_REVIEW: {key} {spec}")
        cores = sum(int(term.split("×")[0]) if "×" in term else 1 for term in spec.split("+"))
        count = matrix.get("count_map", {}).get(str(cores), cores)
        trace.update(cores=cores, checked_cores=count)
    if count < matrix.get("minimum_count", 1):
        raise PipelineError(f"MATRIX_CORE_MINIMUM: {key} {spec}")
    core_found = False
    for band in matrix["voltages"][level]:
        lower, upper = band["cores"]
        if not lower <= count <= upper or ("width" in band and trace.get("width") != band["width"]):
            continue
        core_found = True
        if "sizes" in band:
            matched = set(sections) <= {_decimal(v) for v in band["sizes"]}
        else:
            lo, hi = map(_decimal, band["section_mm2"])
            matched = all(lo <= v <= hi for v in sections)
        if matched:
            trace.update(status="MATCH", band=band)
            if not matrix.get("review_reason"):
                return trace, None
            trace["reason"] = matrix["review_reason"]
            break
    message = f"PRODUCT_MATRIX_REVIEW: {product['base_code']} {voltage} {spec} [{key} {matrix['source']}]"
    if not core_found:
        trace["policy"] = matrix["core_policy"]
        trace["reason"] = "CORE_OR_GROUP_RANGE"
    elif "reason" not in trace:
        trace["reason"] = "SECTION_RANGE"
    if trace["policy"] == "HOLD":
        raise PipelineError(message)
    trace["status"] = "REVIEW"
    return trace, {**trace, "severity": "WARN",
                   "code": matrix.get("review_reason", "PRODUCT_MATRIX_REVIEW"), "message": message}


def _sections(spec: str) -> list[Decimal]:
    if not spec:
        return []
    pair = PAIR_RE.search(spec)
    if pair:
        return [_decimal(pair.group("size"))]
    if "+" in spec:
        sections: list[Decimal] = []
        for term in spec.split("+"):
            match = re.fullmatch(r"\s*(?:(\d+)\s*[×xX*]\s*)?(\d+(?:\.\d+)?)\s*", term)
            if match is None:
                return []
            sections.append(_decimal(match.group(2)))
        return sections
    return [_decimal(m.group("size")) for m in SIZE_RE.finditer(spec)]

def _expected_voltage(family: str, spec: str, rule: dict[str, Any]) -> tuple[str | None, str | None]:
    kind = rule["condition"]["kind"]
    expected = rule.get("constraint", {}).get("expected")
    if kind == "NONE":
        return None, None
    if kind == "FIXED":
        return expected, None
    sections = _sections(spec)
    if not sections:
        return None, "VOLTAGE_SECTION_UNRESOLVED"
    main = sections[0]
    if kind == "POWER":
        if main < Decimal("1.5"):
            return None, "VOLTAGE_POWER_SMALL_SECTION_HOLD"
        return "0.6/1kV", None
    if kind == "RV_SECTION":
        return ("300/500V" if main < Decimal("1.5") else "450/750V"), None
    if kind == "SECTION":
        if main <= Decimal("1.0"):
            return "300/500V", None
        if main >= Decimal("1.5"):
            return "450/750V", None
        return None, "VOLTAGE_THRESHOLD_GAP"
    return None, "VOLTAGE_RULE_UNRESOLVED"

def _prepare_source(row):
    raw = str(row.get("raw_model", row.get("model", ""))).strip()
    model = re.sub(r"(?<=\d)\s*[*＊xX]\s*(?=\d)", "×", raw)
    model = re.sub(r"(?<=[ -])(\d+(?:\.\d+)?/\d+)(?=[ -]+\d+×)", r"\1kV", model)
    note = str(row.get("remark", "")).strip()
    model = re.sub(r"-(B[12])\s+(?=\d+×)", r"-\1-", model)
    usage = "黄绿双色接地软铜线"
    if model.endswith(usage):
        model = model.removesuffix(usage).rstrip("，, ")
        if usage not in note:
            note = (note + " " + usage).strip()
    model = re.sub(r"(?:mm²|mm2)$", "", model, flags=re.I).strip()
    model = re.sub(r"(?<![A-Z])BV-750-(\d+(?:\.\d+)?)$", r"BV-450/750V-1×\1", model)
    model = re.sub(r"(RVSP(?:-300/300V)?)[- ]+2×(\d+(?:\.\d+)?)$", r"\1-1×2×\2", model)
    return dict(row, raw_model=model, remark=note)


def _parse_row(row, prefix_rules, products, nominal, prefixes):
    raw_model = str(row.get("raw_model", row.get("model", ""))).strip()
    if not raw_model:
        raise PipelineError(f"{row.get('row_id', '?')}: missing model")
    model_after_prefix, prefix_trace = _apply_prefix_mapping(raw_model, prefix_rules)
    product, family_prefix, spec, explicit_voltage = _extract_family_and_remainder(model_after_prefix, products, prefixes)
    if product is None:
        raise PipelineError(f"{row.get('row_id', '?')}: product family not recognized; HOLD: {raw_model}")
    binding = product["runtime"]
    family = binding["voltage_family"]
    rule = product["rule"]
    if rule is None:
        raise PipelineError(f"{row.get('row_id', '?')}: no active voltage rule for {product['base_code']}")
    grade = re.search(r"(?:^|-)(B1|B2)(?:-|$)", model_after_prefix, re.I)
    grade_token = grade.group(1).upper() if grade else None
    if family_prefix.startswith("WDZB1N-") and grade_token:
        raise PipelineError("DUPLICATE_OR_CONFLICTING_FIRE_GRADE")
    spec = re.sub(r"^(?:B1|B2)-+", "", spec, flags=re.I)
    spec = re.sub(r"(?:mm²|mm2|平方)$", "", spec, flags=re.I)
    if binding["spec_check"] in {"POWER", "CONTROL"} and "/" in spec:
        raise PipelineError(f"{row.get('row_id', '?')}: unresolved voltage or product suffix: {raw_model}")
    if binding.get("required_prefix") and not family_prefix.startswith(binding["required_prefix"]):
        raise PipelineError(f"PRODUCT_PREFIX_REQUIRED: {product['base_code']}")
    if binding.get("require_voltage") and not explicit_voltage:
        raise PipelineError(f"EXPLICIT_VOLTAGE_REQUIRED: {product['base_code']}")
    structure = binding.get("structure")
    if structure == "SINGLE" and not re.fullmatch(r"1×\d+(?:\.\d+)?", spec):
        raise PipelineError("HV_SINGLE_CORE_REQUIRED")
    if structure == "MULTICORE_OR_SINGLE" and not re.fullmatch(r"\d+×\d+(?:\.\d+)?", spec):
        raise PipelineError("MINERAL_STRUCTURE_REVIEW")
    if structure == "INSTRUMENT" and not re.fullmatch(r"\d+×[23]×\d+(?:\.\d+)?", spec):
        raise PipelineError("INSTRUMENT_GROUP_STRUCTURE_REVIEW")
    if family in {"BYJ", "BYJR", "BV", "BVR", "BYR"} and re.fullmatch(r"\d+(?:\.\d+)?", spec):
        spec = "1×" + spec
    expected_voltage, voltage_hold = _expected_voltage(family, spec, rule)
    voltage_rule_id = rule["rule_id"]
    alternative = product["matrices"].get(explicit_voltage)
    if alternative and explicit_voltage in alternative[1].get("explicit_alternatives", []):
        expected_voltage, voltage_hold = explicit_voltage, None
        voltage_rule_id = "MATRIX-EXPLICIT-" + alternative[0]
    if voltage_hold:
        raise PipelineError(f"{row.get('row_id', '?')}: {voltage_hold}: {raw_model}")
    if (binding["allow_explicit_mv"]
            and explicit_voltage in MEDIUM_VOLTAGES):
        expected_voltage = explicit_voltage
        voltage_rule_id = "VOLT-XLPE-EXPLICIT-MV"
    if explicit_voltage and expected_voltage and explicit_voltage.upper() != expected_voltage.upper():
        raise PipelineError(f"{row.get('row_id', '?')}: voltage mismatch {explicit_voltage} != {expected_voltage}")
    if expected_voltage is None and explicit_voltage is not None:
        canonical_voltage = explicit_voltage
    else:
        canonical_voltage = expected_voltage
    if rule["condition"]["kind"] == "NONE":
        if explicit_voltage:
            raise PipelineError("DATA_CABLE_POWER_VOLTAGE")
        canonical_voltage = None
    _, active_matrix = product["matrices"][canonical_voltage or "N/A"]
    awg = active_matrix.get("unit") == "AWG"
    if awg and spec:
        if not re.fullmatch(r"[1-9]\d*×2×[1-9]\d*AWG", spec):
            raise PipelineError("DATA_CABLE_AWG_REQUIRED")
        spec = spec.removesuffix("AWG")
    sections = _sections(spec)
    if not sections:
        # A single-core notation such as BVR-2.5 is allowed only when the size is explicit.
        m = re.search(r"(?:^|[-×])(\d+(?:\.\d+)?)(?:mm²|平方)?$", spec)
        if m:
            sections = [_decimal(m.group(1))]
            spec = "1×" + m.group(1)
    if not sections:
        raise PipelineError(f"{row.get('row_id', '?')}: conductor section unresolved: {raw_model}")
    allowed = {_decimal(x) for x in nominal["values_mm2"]}
    if awg:
        allowed = {_decimal(x) for x in range(1, 41)}
    else:
        allowed.update(_decimal(x) for x in active_matrix.get("additional_nominal_mm2", []))
    invalid = [str(x) for x in sections if x not in allowed]
    if invalid:
        raise PipelineError(f"{row.get('row_id', '?')}: nominal section not registered: {invalid}")
    if family_prefix.startswith(("WDZ", "WDU")):
        if binding["material_check"] == "PVC":
            raise PipelineError("LOW_SMOKE_PVC_CONFLICT")
        if binding["material_check"] == "REVIEW":
            raise PipelineError("MATERIAL_EVIDENCE_REQUIRED")
    if not re.fullmatch(r"(?:[1-9]\d*×)+\d+(?:\.\d+)?(?:\+(?:[1-9]\d*×)?\d+(?:\.\d+)?)*", spec):
        raise PipelineError("INVALID_CORE_STRUCTURE")
    if binding["review_single_core_armour"] and spec.startswith("1×"):
        raise PipelineError("SINGLE_CORE_ARMOUR_REVIEW")
    if awg:
        spec += "AWG"
    matrix_trace, warning = _check_matrix(product, canonical_voltage, spec, sections)
    # Preserve fire grade markers exactly; never downgrade B1/B2.
    voltage_part = f"-{canonical_voltage}" if canonical_voltage else ""
    canonical = f"{family_prefix}{voltage_part} {spec}".strip()
    if grade_token and f"-{grade_token}" not in canonical:
        canonical = canonical.replace(voltage_part, f"-{grade_token}{voltage_part}", 1) if voltage_part else canonical.replace(family_prefix, f"{family_prefix}{grade_token}-", 1)
    quantity = _decimal(row.get("quantity"))
    unit = str(row.get("unit", "")).strip()
    conversion_trace = []
    if unit in {"卷", "圈"}:
        quantity *= Decimal("100")
        unit = "m"
        conversion_trace.append({"rule_id": "UNIT-ROLL-100M-001", "factor": "100", "source_unit": "卷/圈", "target_unit": "m"})
    if quantity < 0:
        raise PipelineError(f"{row.get('row_id', '?')}: negative quantity")
    if unit not in SUPPORTED_UNITS:
        raise PipelineError(f"{row.get('row_id', '?')}: unsupported or missing unit {unit!r}")
    remark = str(row.get("remark", "")).strip()
    return {
        "row_id": str(row.get("row_id", "")),
        "raw_model": raw_model,
        "model": canonical,
        "family": family,
        "product_id": product["family_id"],
        "base_code": product["base_code"],
        "identity_status": product["identity_status"],
        "spec_check": binding["spec_check"],
        "composite_check": active_matrix.get("allow_composite", False),
        "size_warning": warning,
        "voltage": canonical_voltage,
        "quantity": quantity,
        "unit": "m" if unit in {"m", "米", "M"} else unit,
        "remark": remark,
        "prefix_rule_ids": prefix_trace,
        "voltage_rule_id": voltage_rule_id,
        "section_unit": "AWG" if awg else "mm²",
        "section_values": [str(x) for x in sections],
        "conductor_colors": row.get("conductor_colors"),
        "color_segments": row.get("color_segments"),
        "rule_trace": [{"rule_id": x, "applied": True} for x in prefix_trace] + [{"rule_id": voltage_rule_id, "applied": True}] + conversion_trace + [matrix_trace],
    }

def _independent_audit(rows: list[dict[str, Any]], aggregate: list[dict[str, Any]]) -> list[str]:
    issues: list[str] = []
    source_total: dict[tuple[str, str, str], Decimal] = defaultdict(Decimal)
    output_total: dict[tuple[str, str, str], Decimal] = defaultdict(Decimal)
    for row in rows:
        key = (row["model"], row["unit"])
        source_total[key] += row["quantity"]
    for row in aggregate:
        key = (row["model"], row["unit"])
        output_total[key] += _decimal(row["quantity"])
    if source_total != output_total:
        issues.append("INDEPENDENT_QUANTITY_CONSERVATION_FAILED")
    for row in aggregate:
        model = row["model"]
        if VOLTAGE_RE.search(model) is None and row["family"] != "NO_POWER_VOLTAGE":
            issues.append(f"INDEPENDENT_VOLTAGE_MISSING:{model}")
        if not row["voltage_rule_id"]:
            issues.append(f"INDEPENDENT_VOLTAGE_RULE_MISSING:{model}")
    return issues

def _serialize_tsv5(aggregate: list[dict[str, Any]]) -> tuple[str | None, list[str]]:
    """Serialize data rows only using the immutable five-column TSV contract.

    Column 4 is intentionally blank. No header row is emitted.
    """
    lines: list[str] = []
    for index, row in enumerate(aggregate, start=1):
        fields = [
            str(row.get("model", "")),
            str(row.get("unit", "")),
            format(_decimal(row.get("quantity")), "f"),
            "",
            str(row.get("remark", "")),
        ]
        if not fields[0] or not fields[1]:
            return None, [f"TSV5_REQUIRED_FIELD_MISSING:{index}"]
        if any(any(char in value for char in ("\t", "\r", "\n")) for value in fields):
            return None, [f"TSV5_FIELD_CONTAINS_DELIMITER:{index}"]
        line = "\t".join(fields)
        columns = line.split("\t")
        if len(columns) != 5 or columns[3] != "":
            return None, [f"TSV5_COLUMN_CONTRACT_FAILED:{index}"]
        if columns[0].strip() == "型号":
            return None, [f"TSV5_HEADER_ROW_FORBIDDEN:{index}"]
        lines.append(line)
    if not lines:
        return None, ["TSV5_EMPTY_OUTPUT"]
    return "\n".join(lines), []


def _check_power_structure(row, registries):
    if row["spec_check"] != "POWER" and not row.get("composite_check"):
        return
    spec = row["model"].split()[-1]
    if any(term.count("×") > 1 for term in spec.split("+")):
        raise PipelineError("POWER_STRUCTURE_REVIEW")
    if spec.count("+") == 2:
        if not re.fullmatch(r"3×[\d.]+(?:\+(?:1×)?[\d.]+){2}", spec) or not re.search(r"(?:^|-)YJV-", row["model"]):
            raise PipelineError("COMPOSITE_STRUCTURE_REVIEW")
    elif "+" in spec:
        if not re.fullmatch(r"(?:3×[\d.]+\+[12]|4×[\d.]+\+1)×[\d.]+", spec):
            raise PipelineError("AUXILIARY_STRUCTURE_REVIEW")
        pairing = validate_auxiliary_cable(registries, spec)["auxiliary_registry"]
        if pairing["match_result"] != "MATCH":
            raise PipelineError(f"AUXILIARY_REFERENCE_REVIEW: {pairing}")


def _output_rows(rows, aggregate_rows, sort_rows):
    groups = defaultdict(list)
    if aggregate_rows:
        for row in aggregate_colour_quantities(rows):
            groups[row["model"], row["unit"], row["remark"]].append(row)
    else:
        groups = {index: [row] for index, row in enumerate(rows)}
    output = []
    for members in groups.values():
        item = dict(members[0])
        item["quantity"] = sum((m["quantity"] for m in members), Decimal(0))
        item["source_row_ids"] = [rid for m in members for rid in m["source_row_ids"]]
        terms = []
        for member in sorted(members, key=lambda m: m["quantity"], reverse=True):
            event = member.get("composite_cable_expansion")
            if event and event["source_core_count"] > 1:
                terms.append(f'{event["source_core_count"]}×{event["source_route_length"]}')
            elif len(members) > 1:
                terms.append(format(member["quantity"], "f"))
        if terms:
            item["remark"] = (item["remark"] + " " + "+".join(terms)).strip()
        output.append(item)
    if sort_rows:
        def order(row):
            head, spec = row["model"].rsplit(" ", 1)
            return head, (1 if row["section_unit"] == "AWG" else -1) * _decimal(row["section_values"][0]), -int(spec.split("×")[0]), spec
        output.sort(key=order)
    return output


def run_pipeline(repo_root: str | Path, source_rows: list[dict[str, Any]], *, aggregate_rows: bool = False, sort_rows: bool = False, expand_row_ids: tuple[str, ...] = (), source_metadata: dict[str, Any] | None = None, authorized_patches: list[dict[str, Any]] | None = None, decision_log_path: str | Path | None = None, execution_id: str | None = None) -> dict[str, Any]:
    """Run the full deterministic V31 list pipeline; no TSV on any HOLD/BLOCK."""
    if not source_rows:
        raise PipelineError("empty source batch")
    ids = [str(row.get("row_id", "")) for row in source_rows]
    if not all(ids) or len(ids) != len(set(ids)):
        raise PipelineError("UNIQUE_SOURCE_IDS_REQUIRED")
    if not isinstance(expand_row_ids, (list, tuple, set, frozenset)) or not set(expand_row_ids).issubset(ids):
        raise PipelineError("INVALID_EXPANSION_SCOPE")
    if type(aggregate_rows) is not bool or type(sort_rows) is not bool:
        raise PipelineError("INVALID_VIEW_OPERATION")
    assets = load_current_rule_assets(repo_root)
    execution_assets = load_execution_rule_assets(repo_root)
    current = assets["registries"]
    inherited = load_inherited_registries(repo_root)
    identity_master = current["Product Identity Master Registry"]["data"]
    prefix_registry = current["Combustion Prefix Mapping Registry"]["data"]
    prefixes = prefix_registry["preserved_prefixes"]
    voltage_registry = current["Voltage Profile Registry"]["data"]
    voltage_rules = [x for x in voltage_registry["rules"] if x.get("status") == "active"]
    if len(voltage_rules) != int(voltage_registry["rule_count"]):
        raise PipelineError("voltage registry active-rule count mismatch")
    products = _product_index(identity_master, voltage_rules)
    aliases = {name: p["base_code"] for name, p in products.items() if name != p["base_code"]}
    nominal = inherited["Conductor Nominal Size Registry"]["data"]
    parsed: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    patch_events: dict[str, list[dict[str, Any]]] = defaultdict(list)
    patched_sources: list[dict[str, Any]] = []
    patches_by_row: dict[str, list[dict[str, Any]]] = defaultdict(list)
    decision_events: list[dict[str, Any]] = []
    if authorized_patches:
        if decision_log_path is None:
            raise PipelineError("PATCH_DECISION_LOG_REQUIRED")
        decision_events = read_decision_log(decision_log_path).get("events", [])
    for patch in authorized_patches or []:
        patches_by_row[str(patch.get("source_row_id", ""))].append(patch)
    for original in source_rows:
        row = dict(original)
        rid = str(row.get("row_id", ""))
        patch_failed = False
        for patch in patches_by_row.get(rid, []):
            decision = validate_authorized_patch(patch, row, decision_events)
            if decision["status"] != "AUTHORIZED":
                findings.append({"row_id": rid, "severity": "HOLD", "message": decision})
                patch_failed = True
                continue
            row[patch["field"]] = patch["new_value"]
            patch_events[rid].append(decision)
        if patch_failed:
            continue
        patched_sources.append(row)
        try:
            prepared = _prepare_source(row)
            normalized = _parse_row(prepared, _active_prefix_rules(prefix_registry), products, nominal, prefixes)
            _check_power_structure(normalized, inherited)
            warning = normalized.pop("size_warning")
            if warning:
                findings.append({**warning, "row_id": rid})
            identity = products[normalized["base_code"]]
            profile = identity["profile"]
            normalized["rule_trace"].append({
                "rule_id": "PRODUCT-IDENTITY", "product_id": normalized["product_id"],
                "identity_status": normalized["identity_status"], **identity["runtime"],
                "common_size_profile": profile["profile_id"] if profile else None,
            })
            normalized["raw_model"] = str(row.get("raw_model", row.get("model", "")))
            if prepared["raw_model"] != normalized["raw_model"]:
                normalized["rule_trace"].append({"rule_id": "SOURCE-PREPARE", "prepared_model": prepared["raw_model"]})
            findings.extend(audit_source_fields(row, normalized, _active_prefix_rules(prefix_registry), aliases))
            normalized["source_row_ids"] = [rid]
            normalized["source_rows"] = [{"row_id": rid, "raw_model": original.get("raw_model", original.get("model")), "quantity": str(original.get("quantity"))}]
            normalized["rule_trace"].append({"rule_id": "SRC-001", "applied": True, "source_row_id": rid, "source_fingerprint": canonical_fingerprint(original)})
            normalized["rule_trace"].extend([{"rule_id": p.get("patch_id") or "AUTHORIZED-PATCH", "authorization_ref": p["authorization_ref"], "applied": True} for p in patch_events[rid]])
            findings.extend(validate_color_phase(normalized))
            findings.extend(validate_color_segments(normalized))
            normalized["conductor_assignments"] = allocate_phase_roles(normalized)
            twisted_rows, twisted_findings = apply_twisted_pair(normalized)
            findings.extend(twisted_findings)
            for twisted in twisted_rows:
                findings.extend(validate_ryjsp(twisted["model"]))
                byj_rows, byj_findings = expand_byj_circuit(twisted)
                findings.extend(byj_findings)
                for byj_row in byj_rows:
                    composite_rows, composite_findings = expand_composite_cable_to_single_cores(byj_row)
                    findings.extend(composite_findings)
                    transformed = any(item["model"] != normalized["model"] or
                                      item["quantity"] != normalized["quantity"] for item in composite_rows)
                    authorized_ryjs_adjustment = any(
                        trace.get("rule_id") == "RYJS-EVEN-CORE-MINIMUM-001"
                        for trace in twisted.get("rule_trace", [])
                    )
                    if transformed and rid not in expand_row_ids and not authorized_ryjs_adjustment:
                        raise PipelineError("EXPANSION_AUTHORIZATION_REQUIRED")
                    parsed.extend(composite_rows)
        except PipelineError as exc:
            findings.append({"row_id": rid, "severity": "HOLD", "message": str(exc)})
    failed_ids = {f.get("row_id") for f in findings if f["severity"] in {"HOLD", "BLOCK"}}
    patched_sources = [source for source in patched_sources if str(source["row_id"]) not in failed_ids]
    independent_findings = (
        audit_control_identities(parsed, identity_master)
        + audit_twisted_pair(patched_sources, parsed)
        + audit_byj_expansion(patched_sources, parsed)
        + audit_composite_cable_to_single_core(patched_sources, parsed)
    )
    findings.extend(independent_findings)
    blocking_findings = [x for x in findings if x.get("severity") in {"HOLD", "BLOCK"}]
    warnings = [x for x in findings if x.get("severity") == "WARN"]
    if blocking_findings:
        return {"status": "HOLD", "tsv": None, "rows": parsed, "findings": blocking_findings, "warnings": warnings, "audits": {"independent_findings": independent_findings}, "runtime": {"engine_version": assets["engine_version"], "rule_assets": {k: v["registry_hash"] for k, v in current.items()}}}
    aggregate = _output_rows(parsed, aggregate_rows, sort_rows)
    audit = _independent_audit(parsed, aggregate)
    before = Counter(rid for row in parsed for rid in row["source_row_ids"])
    after = Counter(rid for row in aggregate for rid in row["source_row_ids"])
    if before != after:
        audit.append("SOURCE_COVERAGE_MISMATCH")
    source_fingerprint = canonical_fingerprint(source_rows)
    source_path = (source_metadata or {}).get("path")
    if source_path:
        import hashlib
        source_bytes = Path(source_path).read_bytes()
        source_sha256 = hashlib.sha256(source_bytes).hexdigest()
    else:
        source_sha256 = source_fingerprint
    rule_asset_fingerprints = {k: {"version": v["registry_version"], "git_blob_sha": v["registry_hash"]} for k, v in current.items()}
    provenance = []
    for row in parsed:
        source_id = str(row.get("row_id", ""))
        source = next((x for x in source_rows if str(x.get("row_id", "")) == source_id), {})
        provenance.append(build_row_provenance(source, row, rule_asset_fingerprints, patch_events.get(source_id, [])))
    if audit:
        return {"status": "BLOCK", "tsv": None, "rows": parsed, "aggregate": aggregate, "findings": [{"severity": "BLOCK", "message": x} for x in audit]}
    tsv, serialization_issues = _serialize_tsv5(aggregate)
    if serialization_issues:
        return {
            "status": "BLOCK",
            "tsv": None,
            "rows": parsed,
            "aggregate": aggregate,
            "findings": [{"severity": "BLOCK", "message": issue} for issue in serialization_issues],
            "warnings": warnings,
        }
    return {
        "status": "PASS", "tsv": tsv, "rows": parsed,
        "aggregate": [{"model": x["model"], "unit": x["unit"], "quantity": format(x["quantity"], "f"), "remark": x["remark"], "source_row_ids": x["source_row_ids"]} for x in aggregate],
        "findings": [], "warnings": warnings, "audit": {"status": "PASS", "checks": ["source-row parse coverage", "nominal-size registry", "product matrix routing", "voltage registry", "RYJS/RYJSP pair-count and quantity gate", "BYJ three-single-core circuit expansion", "composite YJV 3+1+1 to single-core expansion", "colour/phase allocation", "quantity conservation", "serialized voltage completeness", "source and authorization provenance"], },
        "provenance": {"execution_id": execution_id, "execution_rule_manifest_version": execution_assets["manifest_version"], "execution_rule_modules": execution_assets["modules"], "source_ref": (source_metadata or {}).get("source_ref", "canonical-source-rows"), "source_sha256": source_sha256, "source_row_count": len(source_rows), "rows": provenance, "input_fingerprint": source_fingerprint, "authorized_patch_count": sum(len(x) for x in patch_events.values())},
        "runtime": {"engine_version": assets["engine_version"], "runtime_manifest": assets["manifest_path"], "rule_assets": {k: {"version": v["registry_version"], "sha256": v["registry_hash"]} for k, v in current.items()}, "inherited_registries": {k: {"version": v["registry_version"], "sha256": v["registry_hash"]} for k, v in inherited.items()}}
    }
