"""Reusable mapping presets and one-pass HOLD decision table helpers for V30.1."""
from __future__ import annotations

import json
import re
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

from v30core.compat.beta2_engine_snapshot import PREFIX_SUSPECT_MAP, fmt, normalize_x, preprocess_model_text

DEFAULT_PRESETS_PATH = Path(__file__).resolve().parent / "rules" / "presets.json"

PVC_TO_HALOGEN_FREE_PRODUCT = {
    "RVVSP": "RYYSP",
    "RVVP": "RYYP",
    "RVSP": "RYSP",
    "RVS": "RYS",
    "RVV": "RYY",
    "RV": "RY",
    "YJV": "YJY",
    "YJLV": "YJLY",
    "KYJVRP": "KYJYRP",
    "KYJVR": "KYJYR",
    "KYJVP": "KYJYP",
    "KYJV": "KYJY",
    "KVVRP": "KYYRP",
    "KVVR": "KYYR",
    "KVVP": "KYYP",
    "KVV": "KYY",
    "BVR": "BYJR",
    "BV": "BYJ",
}


def load_presets(presets_path: Optional[Path] = None) -> dict[str, dict[str, Any]]:
    path = presets_path or DEFAULT_PRESETS_PATH
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("presets", {})


def resolve_project_mappings(
    explicit_mappings: Optional[list[dict[str, Any]]] = None,
    preset_names: Optional[list[str]] = None,
    presets_path: Optional[Path] = None,
    rows: Optional[list[dict[str, Any]]] = None,
) -> list[dict[str, Any]]:
    """Expand named presets (including pattern rules) and merge with explicit mappings."""
    presets = load_presets(presets_path)
    merged: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    def _norm_key(m: dict[str, Any]) -> str:
        return normalize_x(str(m.get("source_model", ""))).strip().upper()

    for item in explicit_mappings or []:
        key = _norm_key(item)
        if key:
            seen_keys.add(key)
        merged.append(dict(item))

    for name in preset_names or []:
        if name not in presets:
            raise ValueError(f"Unknown mapping preset: {name!r}")
        preset = presets[name]
        default_auth = preset.get("authorization_ref") or f"PRESET-{name.upper()}"
        for entry in preset.get("mappings", []):
            key = _norm_key(entry)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            item = dict(entry)
            item.setdefault("scope", "current-batch")
            item.setdefault("authorization_ref", default_auth)
            item.setdefault("preset", name)
            merged.append(item)
        for rule_name in preset.get("pattern_rules", []):
            if rule_name == "wdz_yjv_to_yjy" and rows:
                for r in rows:
                    raw = str(r.get("model", r.get("model_text", ""))).strip()
                    key = normalize_x(raw).strip().upper()
                    if not key or key in seen_keys:
                        continue
                    if re.match(r"^\s*(?:WDZ|WDU)[A-Z]*-YJV(?![A-Z])", raw, re.I):
                        target = re.sub(r"(?<=-)YJV(?![A-Z])", "YJY", raw, count=1, flags=re.I)
                        armor_rewritten = False
                        target_armor = re.sub(r"(?<=YJY)([234679])2(?=-|\s|$)", r"\g<1>3", target, count=1, flags=re.I)
                        if target_armor != target:
                            target = target_armor
                            armor_rewritten = True
                        seen_keys.add(key)
                        merged.append({
                            "source_model": raw,
                            "target_model": target,
                            "scope": "current-batch",
                            "authorization_ref": default_auth,
                            "preset": name,
                        })
                        note = "WDZ+YJV按规则更正为YJY（含外护套2→3）" if armor_rewritten else "WDZ+YJV按规则更正为YJY"
                        existing_remark = str(r.get("remark", "") or "").strip()
                        if note not in existing_remark:
                            r["remark"] = "；".join(x for x in (existing_remark, note) if x)
    return merged


def _suggest_target_for_row(row: dict[str, Any]) -> tuple[Optional[str], str]:
    findings = row.get("findings", [])
    codes = [f.get("code") for f in findings]
    ast = row.get("ast", {})
    raw = str(row.get("raw_model", ""))
    cleaned, _ = preprocess_model_text(raw)
    cleaned = normalize_x(cleaned)

    if "HALOGEN_FREE_PVC_CONFLICT" in codes:
        prod = ast.get("product")
        replacement = PVC_TO_HALOGEN_FREE_PRODUCT.get(prod or "")
        if replacement:
            suggested = re.sub(rf"(?<![A-Z]){re.escape(prod)}(?=[\s\-0-9]|$)", replacement, cleaned, count=1, flags=re.I)
            note = f"低烟无卤前缀与PVC代号 {prod} 冲突，按无卤体系建议替换为 {replacement}"
            if prod == "RV":
                note += "（若为消防双绞信号线请核对是否应为 RYJS）"
            return suggested, note

    for f in findings:
        if f.get("code") == "UNKNOWN_TOKENS" and f.get("suggested_prefix_fixes"):
            fix = f["suggested_prefix_fixes"][0]
            old_p, new_p = fix.split("->", 1)
            suggested = re.sub(rf"^\s*{re.escape(old_p)}(?=-)", new_p, cleaned, count=1, flags=re.I)
            return suggested, f"疑似前缀缺字（{fix}），需人工确认"

    if "VOLTAGE_UNRESOLVED" in codes:
        return None, "缺少明确电压等级（如 300/300V 或 300/500V），或核对产品代号（如 RY→RYJS）"

    if "UNKNOWN_PRODUCT" in codes:
        return None, "未识别具体电缆型号，需人工指定标准型号"

    return None, "; ".join(f.get("message", "") for f in findings if f.get("message"))


def build_hold_decision_table(source_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Group all HOLD rows into a deduplicated decision table + mapping template."""
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    for row in source_rows:
        if row.get("status") != "HOLD":
            continue
        raw = str(row.get("raw_model", ""))
        key_model = normalize_x(raw).strip().upper()
        codes = tuple(sorted({str(f.get("code", "UNKNOWN")) for f in row.get("findings", [])}))
        primary_code = codes[0] if codes else "HOLD"
        gkey = (key_model, primary_code)
        qty = Decimal(str(row.get("quantity", "0")))
        if gkey not in groups:
            suggested_target, note = _suggest_target_for_row(row)
            groups[gkey] = {
                "source_model": raw,
                "normalized_key": key_model,
                "unit": row.get("unit", "m"),
                "total_quantity": Decimal("0"),
                "row_ids": [],
                "codes": list(codes),
                "primary_code": primary_code,
                "suggested_target": suggested_target,
                "suggestion_note": note,
            }
        g = groups[gkey]
        g["total_quantity"] += qty
        g["row_ids"].append(row.get("row_id"))

    items: list[dict[str, Any]] = []
    mapping_template: list[dict[str, Any]] = []
    for g in sorted(groups.values(), key=lambda x: (x["primary_code"], -x["total_quantity"], x["source_model"])):
        qty_str = fmt(g["total_quantity"])
        items.append({
            "source_model": g["source_model"],
            "unit": g["unit"],
            "total_quantity": qty_str,
            "row_count": len(g["row_ids"]),
            "row_ids": g["row_ids"],
            "codes": g["codes"],
            "primary_code": g["primary_code"],
            "suggested_target": g["suggested_target"],
            "suggestion_note": g["suggestion_note"],
        })
        mapping_template.append({
            "source_model": g["source_model"],
            "target_model": g["suggested_target"] or "<FILL_TARGET_MODEL>",
            "scope": "current-batch",
            "authorization_ref": "<FILL_AUTH_REF>",
            "note": g["suggestion_note"],
        })

    return {
        "hold_group_count": len(items),
        "hold_row_count": sum(x["row_count"] for x in items),
        "items": items,
        "mapping_template": mapping_template,
    }
