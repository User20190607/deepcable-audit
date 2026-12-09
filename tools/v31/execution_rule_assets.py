"""Fail-closed integrity loader for executable V31 rule modules."""
from __future__ import annotations
import hashlib,json
from pathlib import Path

MANIFEST="registries/v31/execution_rule_manifest.v1.json"
class ExecutionRuleAssetError(RuntimeError): pass

def _git_blob_sha(data:bytes)->str:
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()

def load_execution_rule_assets(repo_root):
    root=Path(repo_root).resolve()
    path=root/MANIFEST
    if not path.is_file(): raise ExecutionRuleAssetError("EXECUTION_RULE_MANIFEST_MISSING")
    try: manifest=json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc: raise ExecutionRuleAssetError(f"EXECUTION_RULE_MANIFEST_INVALID:{exc}") from exc
    if manifest.get("manifest_id")!="V31_EXECUTION_RULE_MANIFEST" or manifest.get("status")!="ACTIVE":
        raise ExecutionRuleAssetError("EXECUTION_RULE_MANIFEST_NOT_ACTIVE")
    loaded={}
    for item in manifest.get("modules",[]):
        module_id=item.get("module_id"); rel=item.get("path")
        if not module_id or not rel or module_id in loaded: raise ExecutionRuleAssetError("EXECUTION_RULE_ENTRY_INVALID")
        target=(root/rel).resolve()
        if root not in target.parents or not target.is_file(): raise ExecutionRuleAssetError(f"EXECUTION_RULE_MODULE_MISSING:{rel}")
        actual=_git_blob_sha(target.read_bytes())
        if actual!=item.get("expected_git_blob_sha"): raise ExecutionRuleAssetError(f"EXECUTION_RULE_MODULE_HASH_MISMATCH:{module_id}")
        loaded[module_id]={"path":rel,"git_blob_sha":actual}
    if len(loaded)!=len(manifest.get("modules",[])) or len(loaded)<6:
        raise ExecutionRuleAssetError("EXECUTION_RULE_INVENTORY_INCOMPLETE")
    return {"manifest_version":manifest["manifest_version"],"modules":loaded}
