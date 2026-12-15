"""V31 HERD quotation regressions. Run from the repository root with unittest."""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from tools.v31.pipeline import run_pipeline
from tools.v31.rule_freeze import append_decision

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets/v31/herd/supplements/qrev"


def load(name):
    lines = (DATA / (name + ".jsonl")).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


CONFIRMED = load("adjudicated")
PENDING = load("pending")


def sources(case):
    raw = case["raw_input"]
    lengths = [raw["quantity"]]
    if "second_segment" in raw:
        lengths.append(raw["second_segment"])
    return [dict(row_id=f"fixture-{index}", raw_model=raw["model"], unit=raw["unit"],
                 quantity=quantity, remark=f"seg-{index}")
            for index, quantity in enumerate(lengths)]


def execute(case, *, decision="CONFIRMED"):
    """Use the raw entry point. Only the four batch aliases get a test-only decision."""
    rows = sources(case)
    data = case["raw_input"]
    if "batch_model" not in data:
        ids = (rows[0]["row_id"],) if data.get("authorize_expansion") else ()
        return run_pipeline(ROOT, rows, expand_row_ids=ids)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "synthetic-decisions.json"
        event = append_decision(
            path, batch_id="QREV-FIXTURE", topic=case["case_id"],
            decision=data["batch_model"], scope="single-row", decision_status=decision,
            authorization_source="synthetic-unittest", actor="qrev-fixture",
            effective_ruleset_version="V31.1",
        )
        patch = dict(authorization_ref=event["event_id"], actor=event["actor"],
                     scope=event["scope"], reason="test only", source_row_id=rows[0]["row_id"],
                     field="raw_model", new_value=data["batch_model"])
        return run_pipeline(ROOT, rows, authorized_patches=[patch], decision_log_path=path)


def validate_tsv(case, tsv):
    """Independent final-output check. Do not read the pipeline's intermediate fields."""
    raw, expected = case["raw_input"], case["expected_behavior"]
    if case["status"] != "ADJUDICATED" or expected["status"] != "PASS":
        raise ValueError("no approved output")
    if not isinstance(tsv, str):
        raise ValueError("no TSV")
    lines = tsv.splitlines()
    original = sources(case)
    if len(lines) != len(original):
        raise ValueError("unexpected row count")
    for index, (line, before) in enumerate(zip(lines, original)):
        fields = line.split("\t")
        if len(fields) != 5 or fields[3]:
            raise ValueError("TSV-5 or remark")
        model, unit, amount = fields[:3]
        if model != expected["model"] or unit != expected["unit"]:
            raise ValueError(f"wanted {expected['model']} in m, got {model} in {unit}")
        quantity = expected["quantity"] if index == 0 else raw["second_segment"]
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", amount) or Decimal(amount) != Decimal(quantity):
            raise ValueError(f"wanted {quantity} in column 3, got {amount}")
        if fields[4] != before["remark"]:
            raise ValueError("remark moved or lost")
        if case["category"] in {"TWO_CORE", "SHIELDED_PAIR"}:
            cores, section = raw["model"].rsplit("-", 1)[1].split("*")
            pairs, odd = divmod(int(cores), 2)
            shielded = case["category"] == "SHIELDED_PAIR"
            spec = (f"{pairs}×" if shielded else "") + "2×" + section
            if odd or not model.endswith(" " + spec):
                raise ValueError("pair structure")
            factor = 1 if shielded else pairs
            if Decimal(amount) != Decimal(before["quantity"]) * factor:
                raise ValueError("quantity factor")


class QuoteReviewPipeline(unittest.TestCase):
    """One discoverable, strict pipeline test per adjudicated example."""

    def check_case(self, case):
        expected = case["expected_behavior"]
        result = execute(case)
        self.assertEqual(result["status"], expected["status"],
                         (case["case_id"], result.get("tsv"), result.get("findings")))
        if expected["status"] == "HOLD":
            self.assertIsNone(result["tsv"])
            self.assertTrue(any(expected["reason_contains"] in str(f)
                                for f in result["findings"]), result["findings"])
            return
        try:
            validate_tsv(case, result["tsv"])
        except ValueError as exc:
            self.fail(f"{case['case_id']}: {exc}")
        provenance = result["provenance"]
        originals = sources(case)
        self.assertEqual(provenance["source_row_count"], len(originals))
        self.assertEqual(len(provenance["rows"]), len(originals))
        for src, trace in zip(originals, provenance["rows"]):
            self.assertEqual(trace["raw_model"], src["raw_model"])
            self.assertEqual(Decimal(trace["source_quantity"]), Decimal(src["quantity"]))
            self.assertEqual(trace["normalized_model"], expected["model"])
        if "batch_model" in case["raw_input"]:
            self.assertEqual(provenance["authorized_patch_count"], 1)
            self.assertEqual(provenance["rows"][0]["patch_events"][0]["after"],
                             case["raw_input"]["batch_model"])


def make_test(case):
    def test(self):
        self.check_case(case)
    test.__doc__ = case["case_id"] + " " + case["category"]
    return test


for item in CONFIRMED:
    suffix = item["case_id"].split("-")[-1] + "_" + item["category"].lower()
    setattr(QuoteReviewPipeline, "test_qrev_" + suffix, make_test(item))


class ReviewControls(unittest.TestCase):
    def test_catalog_and_scope(self):
        metadata = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
        for name, group in [("adjudicated", CONFIRMED), ("pending", PENDING)]:
            text = (DATA / (name + ".jsonl")).read_text(encoding="utf-8")
            self.assertEqual(hashlib.sha256(text.encode()).hexdigest(),
                             metadata["sha256"][name + ".jsonl"])
            self.assertEqual(len(group), metadata["counts"][name])
        ids = [c["case_id"] for c in CONFIRMED + PENDING]
        self.assertEqual(ids, [f"HERD-QREV-{i:04d}" for i in range(1, 42)])
        for case in CONFIRMED + PENDING:
            self.assertTrue(case["evidence"]["decision"] and case["failure_mode"])
            self.assertEqual(case["raw_input"]["quantity"], "13")
            if case in PENDING:
                self.assertEqual(case["status"], "PENDING_REVIEW")
                self.assertEqual(case["execution"], {"test_layer": "NONE", "blocking": False})
                self.assertEqual(case["scope"]["type"], "UNRESOLVED")
                self.assertEqual(set(case["expected_behavior"]), {"status", "question"})
                self.assertEqual(case["expected_behavior"]["status"], "UNRESOLVED")
            else:
                self.assertEqual(case["status"], "ADJUDICATED")
                self.assertEqual(case["execution"], {"test_layer": "PIPELINE", "blocking": True})
                self.assertIn(case["expected_behavior"]["status"], {"PASS", "HOLD"})
            if "batch_model" in case["raw_input"]:
                self.assertEqual(case["scope"]["type"], "BATCH_BOUND")
                self.assertEqual(case["category"], "BATCH_ALIAS")
        for path in (DATA.parents[1] / "cases").glob("*/*.jsonl"):
            seed = {json.loads(s)["case_id"] for s in path.read_text(encoding="utf-8").splitlines()}
            self.assertTrue(seed.isdisjoint(ids))

    def test_batch_alias_not_global_or_pending(self):
        scoped = [c for c in CONFIRMED if "batch_model" in c["raw_input"]]
        self.assertEqual(len(scoped), 4)
        for c in scoped:
            with self.subTest(case=c["case_id"]):
                actual = run_pipeline(ROOT, sources(c))
                if actual["status"] == "PASS":
                    self.assertNotEqual(actual["tsv"].split("\t")[0], c["expected_behavior"]["model"])
                else:
                    self.assertEqual(actual["status"], "HOLD")
                    self.assertIsNone(actual["tsv"])
                denied = execute(c, decision="PENDING")
                self.assertEqual(denied["status"], "HOLD")
                self.assertIsNone(denied["tsv"])
                self.assertIn("PATCH_AUTHORIZATION_NOT_IN_DECISION_LOG", str(denied["findings"]))

    def test_no_expansion_without_row_approval(self):
        for c in CONFIRMED:
            if c["raw_input"].get("authorize_expansion"):
                with self.subTest(case=c["case_id"]):
                    actual = run_pipeline(ROOT, sources(c))
                    self.assertEqual(actual["status"], "HOLD")
                    self.assertIsNone(actual["tsv"])

    def test_generic_expansion_never_releases_seven_core_finished_wire(self):
        # Check only the product invariant. This grants no spare-core or quantity policy.
        cases = [c for c in CONFIRMED if c["category"] == "NO_EXPANSION_APPROVAL"
                 and c["raw_input"]["model"].endswith("-7*1.5")]
        self.assertEqual(len(cases), 3)
        invalid = []
        for c in cases:
            rows = sources(c)
            result = run_pipeline(ROOT, rows, expand_row_ids=(rows[0]["row_id"],))
            if result["status"] == "HOLD":
                self.assertIsNone(result["tsv"])
                continue
            self.assertEqual(result["status"], "PASS")
            self.assertTrue(result["tsv"])
            for line in result["tsv"].splitlines():
                model = line.split("\t")[0]
                if not model.endswith(" 2×1.5"):
                    invalid.append((c["case_id"], model))
        self.assertEqual(invalid, [], "A generic expansion flag cannot waive the two-core constraint")

    def test_canonical_output_stays_stable(self):
        for c in CONFIRMED:
            e = c["expected_behavior"]
            if e["status"] != "PASS":
                continue
            with self.subTest(case=c["case_id"]):
                row = dict(row_id="stable", raw_model=e["model"], quantity=e["quantity"], unit="m")
                result = run_pipeline(ROOT, [row])
                self.assertEqual(result["status"], "PASS", result.get("findings"))
                self.assertEqual(result["tsv"], "\t".join([e["model"], "m", e["quantity"], "", ""]))

    def test_pair_output_rejects_wrong_product_or_amount(self):
        for c in CONFIRMED:
            if c["category"] not in {"TWO_CORE", "SHIELDED_PAIR"}:
                continue
            e = c["expected_behavior"]
            fields = [e["model"], "m", e["quantity"], "", "seg-0"]
            validate_tsv(c, "\t".join(fields))
            core = e["model"].rsplit(" ", 1)[0]
            wrong = "4×1.5" if c["category"] == "TWO_CORE" else "2×1.5"
            for col, val in [(0, core + " " + wrong), (1, "卷"), (2, str(Decimal(e["quantity"]) + 1)),
                             (3, "seg-0"), (4, "")]:
                with self.subTest(case=c["case_id"], field=col):
                    changed = fields.copy()
                    changed[col] = val
                    with self.assertRaises(ValueError):
                        validate_tsv(c, "\t".join(changed))

    def test_note_cannot_substitute_for_quantity(self):
        for c in CONFIRMED:
            if c["raw_input"].get("authorize_expansion"):
                e = c["expected_behavior"]
                note = "seg-0 " + e["quantity"] + " m"
                bad = "\t".join([e["model"], "m", c["raw_input"]["quantity"], "", note])
                with self.assertRaisesRegex(ValueError, "column 3"):
                    validate_tsv(c, bad)

    def test_print_and_internal_model_separated_in_fixtures(self):
        seen = set()
        for c in CONFIRMED:
            expected = c["expected_behavior"]
            if "internal_model" not in expected:
                continue
            printed = expected["model"].split("-0.6/")[0]
            m = re.fullmatch(r"WDZ[ABC]?(N?)-YJY-(B[12])", printed)
            self.assertIsNotNone(m)
            self.assertEqual(expected["internal_model"], f"WDZ{m[2]}{m[1]}-YJY")
            seen.add((m[1], m[2]))
        self.assertEqual(seen, {("", "B1"), ("N", "B1"), ("", "B2"), ("N", "B2")})


if __name__ == "__main__":
    unittest.main()
