import unittest

from tools.v31.registry_execution_gate import (
    AUXILIARY_CORE_SIZING,
    CONDUCTOR_NOMINAL_SIZE,
    validate_registry_execution,
)


def evidence(name, rule_id):
    return {
        "registry_name": name,
        "registry_version": "1.0.0",
        "registry_hash": "sha256:fixture",
        "lookup_key": "3x150+2x70",
        "execution_id": "exec-001",
        "input_fingerprint": "sha256:input",
        "lookup_performed": True,
        "matched_rule_id": rule_id,
        "match_result": "MATCH",
    }


class MandatoryRegistryExecutionGateTests(unittest.TestCase):
    def setUp(self):
        self.features = {"has_auxiliary_cores": True, "execution_id": "exec-001", "input_fingerprint": "sha256:input"}

    def test_missing_both_registries_blocks(self):
        result = validate_registry_execution(self.features, [])
        self.assertEqual(result.status, "BLOCK")
        self.assertEqual(
            {issue.code for issue in result.issues},
            {"REGISTRY_NOT_QUERIED"},
        )

    def test_only_auxiliary_registry_blocks(self):
        result = validate_registry_execution(
            self.features,
            [evidence(AUXILIARY_CORE_SIZING, "AUX-3P2-150-70")],
        )
        self.assertEqual(result.status, "BLOCK")
        self.assertIn(
            CONDUCTOR_NOMINAL_SIZE,
            {issue.registry_name for issue in result.issues},
        )

    def test_both_registry_matches_pass(self):
        result = validate_registry_execution(
            self.features,
            [
                evidence(AUXILIARY_CORE_SIZING, "AUX-3P2-150-70"),
                evidence(CONDUCTOR_NOMINAL_SIZE, "CN-150"),
            ],
        )
        self.assertEqual(result.status, "PASS")
        self.assertEqual(len(result.verified_registries), 2)

    def test_registry_no_match_blocks(self):
        item = evidence(AUXILIARY_CORE_SIZING, "AUX-UNKNOWN")
        item["match_result"] = "NO_MATCH"
        result = validate_registry_execution(
            self.features,
            [
                item,
                evidence(CONDUCTOR_NOMINAL_SIZE, "CN-150"),
            ],
        )
        self.assertEqual(result.status, "BLOCK")
        self.assertIn(
            "REGISTRY_RESULT_NOT_MATCH",
            {issue.code for issue in result.issues},
        )

    def test_unrecorded_lookup_blocks(self):
        item = evidence(AUXILIARY_CORE_SIZING, "AUX-3P2-150-70")
        item["lookup_performed"] = False
        result = validate_registry_execution(
            self.features,
            [
                item,
                evidence(CONDUCTOR_NOMINAL_SIZE, "CN-150"),
            ],
        )
        self.assertEqual(result.status, "BLOCK")
        self.assertIn(
            "LOOKUP_NOT_PERFORMED",
            {issue.code for issue in result.issues},
        )


    def test_evidence_from_another_execution_blocks(self):
        item = evidence(AUXILIARY_CORE_SIZING, "AUX-3P2-150-70")
        item["execution_id"] = "stale-execution"
        result = validate_registry_execution(
            self.features,
            [item, evidence(CONDUCTOR_NOMINAL_SIZE, "CN-150")],
        )
        self.assertEqual(result.status, "BLOCK")
        self.assertIn("EXECUTION_ID_MISMATCH", {issue.code for issue in result.issues})

    def test_evidence_for_another_input_blocks(self):
        item = evidence(AUXILIARY_CORE_SIZING, "AUX-3P2-150-70")
        item["input_fingerprint"] = "sha256:other-input"
        result = validate_registry_execution(
            self.features,
            [item, evidence(CONDUCTOR_NOMINAL_SIZE, "CN-150")],
        )
        self.assertEqual(result.status, "BLOCK")
        self.assertIn("INPUT_FINGERPRINT_MISMATCH", {issue.code for issue in result.issues})

    def test_missing_registry_hash_blocks(self):
        item = evidence(AUXILIARY_CORE_SIZING, "AUX-3P2-150-70")
        del item["registry_hash"]
        result = validate_registry_execution(
            self.features,
            [
                item,
                evidence(CONDUCTOR_NOMINAL_SIZE, "CN-150"),
            ],
        )
        self.assertEqual(result.status, "BLOCK")
        self.assertIn(
            "MISSING_PROVENANCE",
            {issue.code for issue in result.issues},
        )


    def test_computer_instrumentation_registry_is_required(self):
        features = {
            "computer_instrumentation_shielded_cable": True,
            "additional_required_registries": [
                "Computer & Instrumentation Shielded Cable Registry"
            ],
        }
        result = validate_registry_execution(features, [])
        self.assertEqual(result.status, "BLOCK")
        self.assertIn(
            "Computer & Instrumentation Shielded Cable Registry",
            {issue.registry_name for issue in result.issues},
        )


if __name__ == "__main__":
    unittest.main()
