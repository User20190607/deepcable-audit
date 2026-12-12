import json
import tempfile
import unittest
from pathlib import Path
from tools.v31.execution_rule_assets import load_execution_rule_assets, ExecutionRuleAssetError

ROOT=Path(__file__).resolve().parents[2]

class ExecutionRuleAssetTests(unittest.TestCase):
    def test_all_executable_rules_are_pinned_and_load(self):
        result=load_execution_rule_assets(ROOT)
        self.assertEqual(len(result["modules"]),8)
        self.assertIn("V31-PROVENANCE",result["modules"])
        self.assertIn("V31-COMPOSITE-TO-SINGLE-CORE",result["modules"])

    def test_modified_module_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"registries/v31").mkdir(parents=True)
            (root/"tools/v31").mkdir(parents=True)
            manifest=json.loads((ROOT/"registries/v31/execution_rule_manifest.v1.json").read_text())
            (root/"registries/v31/execution_rule_manifest.v1.json").write_text(json.dumps(manifest))
            for item in manifest["modules"]:
                target=root/item["path"]
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((ROOT/item["path"]).read_bytes())
            target=root/manifest["modules"][1]["path"]
            target.write_text(target.read_text()+"# tampered\n")
            with self.assertRaises(ExecutionRuleAssetError):
                load_execution_rule_assets(root)

if __name__=="__main__":
    unittest.main()
