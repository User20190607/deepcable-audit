"""Per-row lineage and explicitly authorized patch validation."""
import hashlib,json
from typing import Any

def canonical_fingerprint(value: Any)->str:
    raw=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def validate_authorized_patch(patch:dict,source_row:dict,decision_events:list[dict]|None=None)->dict:
    required=("authorization_ref","actor","scope","reason","source_row_id","field","new_value")
    missing=[k for k in required if patch.get(k) in (None,"")]
    if missing: return {"status":"BLOCK","code":"PATCH_AUTHORIZATION_INCOMPLETE","missing":missing}
    events=decision_events or []
    event=next((e for e in events if patch["authorization_ref"] in {e.get("event_id"),e.get("event_hash")}),None)
    if event is None or event.get("decision_status")!="CONFIRMED":
      return {"status":"BLOCK","code":"PATCH_AUTHORIZATION_NOT_IN_DECISION_LOG"}
    if str(event.get("actor"))!=str(patch["actor"]) or str(event.get("scope"))!=str(patch["scope"]):
      return {"status":"BLOCK","code":"PATCH_AUTHORIZATION_ACTOR_OR_SCOPE_MISMATCH"}
    if str(patch["source_row_id"])!=str(source_row.get("row_id")):
      return {"status":"BLOCK","code":"PATCH_SCOPE_ROW_MISMATCH"}
    if patch["scope"] not in {"single-row","current-batch"}:
      return {"status":"BLOCK","code":"PATCH_SCOPE_UNSUPPORTED"}
    allowed={"raw_model","quantity","unit","remark","auxiliary_conductor_roles","conductor_roles","conductor_colors","color_segments"}
    if patch["field"] not in allowed:
      return {"status":"BLOCK","code":"PATCH_FIELD_NOT_PATCHABLE","field":patch["field"]}
    return {"status":"AUTHORIZED","patch_id":patch.get("patch_id"),"authorization_ref":patch["authorization_ref"],"actor":patch["actor"],"scope":patch["scope"],"reason":patch["reason"],"field":patch["field"],"before":source_row.get(patch["field"]),"after":patch["new_value"]}

def build_row_provenance(source_row:dict,normalized_row:dict,rule_assets:dict,patch_events:list[dict]|None=None)->dict:
    return {
      "row_id":str(source_row.get("row_id","")),
      "source_row_fingerprint":canonical_fingerprint(source_row),
      "raw_model":source_row.get("raw_model",source_row.get("model")),
      "normalized_model":normalized_row.get("model"),
      "source_quantity":str(source_row.get("quantity")),
      "normalized_quantity":str(normalized_row.get("quantity")),
      "rule_trace":normalized_row.get("rule_trace",[]),
      "prefix_rule_ids":normalized_row.get("prefix_rule_ids",[]),
      "voltage_rule_id":normalized_row.get("voltage_rule_id"),
      "patch_events":patch_events or [],
      "rule_asset_fingerprints":rule_assets,
      "normalized_row_fingerprint":canonical_fingerprint(normalized_row)
    }
