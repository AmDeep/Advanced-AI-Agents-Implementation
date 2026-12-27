import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
from pathlib import Path

from agentlab.observability import RunRecorder, build_artifact_manifest, redact_secrets, write_json_atomic
from agentlab.tools import ApprovalAuthority, PolicyDecision, RiskLevel, ToolPolicy, ToolRegistry, ToolSpec


class ToolObservabilityTests(unittest.TestCase):
    def test_tool_registry_allows_valid_low_risk_tool(self):
        registry = ToolRegistry(ToolPolicy(allowed_tools={"sum_values"}))
        registry.register(ToolSpec(
            "sum_values", "sum a list", ("values",), {"values": list}, RiskLevel.LOW,
            lambda values: sum(values),
        ))
        result = registry.execute("sum_values", {"values": [2, 3, 5]})
        self.assertTrue(result.ok)
        self.assertEqual(result.output, 10)

    def test_tool_registry_fails_closed_for_unknown_or_unallowlisted_tool(self):
        registry = ToolRegistry(ToolPolicy(allowed_tools={"safe"}))
        registry.register(ToolSpec("unsafe", "not allowed", (), {}, RiskLevel.LOW, lambda: "oops"))
        denied = registry.execute("unsafe", {})
        unknown = registry.execute("not_registered", {})
        self.assertEqual(denied.decision, PolicyDecision.DENY.value)
        self.assertFalse(denied.ok)
        self.assertFalse(unknown.ok)

    def test_high_risk_tool_requires_signed_action_bound_approval(self):
        authority = ApprovalAuthority(b"a" * 32)
        registry = ToolRegistry(ToolPolicy(allowed_tools={"publish"}), approval_authority=authority)
        registry.register(ToolSpec("publish", "external publish", ("document_id",), {"document_id": str}, RiskLevel.HIGH, lambda document_id: f"published:{document_id}"))
        arguments = {"document_id": "doc-17"}
        blocked = registry.execute("publish", arguments)
        grant = authority.issue("publish", arguments, approved_by="release-manager")
        allowed = registry.execute("publish", arguments, approval_grant=grant)
        self.assertEqual(blocked.decision, PolicyDecision.REQUIRE_APPROVAL.value)
        self.assertFalse(blocked.ok)
        self.assertTrue(allowed.ok)
        self.assertEqual(allowed.approval_id, grant.approval_id)

    def test_approval_grant_cannot_be_replayed_with_different_tool_or_arguments(self):
        authority = ApprovalAuthority(b"b" * 32)
        registry = ToolRegistry(ToolPolicy(allowed_tools={"publish", "delete"}), approval_authority=authority)
        handler = lambda resource_id: resource_id
        registry.register(ToolSpec("publish", "publish", ("resource_id",), {"resource_id": str}, RiskLevel.HIGH, handler))
        registry.register(ToolSpec("delete", "delete", ("resource_id",), {"resource_id": str}, RiskLevel.HIGH, handler))
        grant = authority.issue("publish", {"resource_id": "resource-A"}, approved_by="operator")
        changed_args = registry.execute("publish", {"resource_id": "resource-B"}, approval_grant=grant)
        changed_tool = registry.execute("delete", {"resource_id": "resource-A"}, approval_grant=grant)
        self.assertEqual(changed_args.decision, PolicyDecision.REQUIRE_APPROVAL.value)
        self.assertEqual(changed_tool.decision, PolicyDecision.REQUIRE_APPROVAL.value)

    def test_approval_grant_expires_and_tampering_is_rejected(self):
        from dataclasses import replace
        now = [1000.0]
        authority = ApprovalAuthority(b"c" * 32, clock=lambda: now[0])
        registry = ToolRegistry(ToolPolicy(allowed_tools={"publish"}), approval_authority=authority)
        registry.register(ToolSpec("publish", "publish", (), {}, RiskLevel.HIGH, lambda: "published"))
        grant = authority.issue("publish", {}, approved_by="operator", ttl_seconds=5)
        forged = replace(grant, approved_by="attacker")
        self.assertEqual(registry.execute("publish", {}, approval_grant=forged).decision, PolicyDecision.REQUIRE_APPROVAL.value)
        now[0] = 1006.0
        self.assertEqual(registry.execute("publish", {}, approval_grant=grant).decision, PolicyDecision.REQUIRE_APPROVAL.value)

    def test_tool_argument_schema_rejects_missing_extra_and_wrong_type(self):
        registry = ToolRegistry(ToolPolicy(allowed_tools={"lookup"}))
        registry.register(ToolSpec("lookup", "lookup by integer", ("record_id",), {"record_id": int}, RiskLevel.LOW, lambda record_id: record_id))
        self.assertFalse(registry.execute("lookup", {}).ok)
        self.assertFalse(registry.execute("lookup", {"record_id": True}).ok)
        self.assertFalse(registry.execute("lookup", {"record_id": 2, "extra": 3}).ok)

    def test_registry_rejects_duplicate_tool_registration(self):
        registry = ToolRegistry(ToolPolicy(allowed_tools={"echo"}))
        item = ToolSpec("echo", "echo", (), {}, RiskLevel.LOW, lambda: "ok")
        registry.register(item)
        with self.assertRaises(ValueError):
            registry.register(item)

    def test_secret_redaction_and_atomic_json(self):
        token = "gsk_" + ("X" * 32)
        self.assertNotIn(token, redact_secrets(f"key={token}"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "data.json"
            write_json_atomic(path, {"prompt": f"token {token}"})
            data = json.loads(path.read_text())
            self.assertNotIn(token, json.dumps(data))

    def test_recorder_sequence_and_artifact_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            recorder = RunRecorder(root / "events.jsonl", run_id="run-1")
            first = recorder.record("start", value=1)
            second = recorder.record("finish", value=2)
            self.assertEqual((first.sequence, second.sequence), (1, 2))
            artifact = root / "report.txt"
            artifact.write_text("evidence", encoding="utf-8")
            manifest = build_artifact_manifest(root, [artifact], run_id="run-1")
            self.assertEqual(manifest["artifacts"][0]["path"], "report.txt")
            self.assertEqual(len(manifest["artifacts"][0]["sha256"]), 64)
            with self.assertRaises(ValueError):
                build_artifact_manifest(root, [Path(directory).parent / "outside.txt"], run_id="run-1")

    def test_registry_rejects_forged_risk_and_non_callable_handler(self):
        registry = ToolRegistry(ToolPolicy(allowed_tools={"publish"}))
        forged = ToolSpec("publish", "publish", (), {}, "high", lambda: "published")  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            registry.register(forged)
        invalid_handler = ToolSpec("publish", "publish", (), {}, RiskLevel.HIGH, None)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            registry.register(invalid_handler)

    def test_unbound_approval_boolean_is_not_accepted_as_a_grant(self):
        registry = ToolRegistry(ToolPolicy(allowed_tools={"publish"}))
        registry.register(ToolSpec("publish", "publish", (), {}, RiskLevel.HIGH, lambda: "ok"))
        result = registry.execute("publish", {}, approval_grant=True)  # type: ignore[arg-type]
        self.assertFalse(result.ok)
        self.assertEqual(result.decision, PolicyDecision.REQUIRE_APPROVAL.value)

    def test_recorder_is_thread_safe_and_resumes_sequence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            recorder = RunRecorder(path, run_id="concurrent-run")
            with ThreadPoolExecutor(max_workers=8) as pool:
                events = list(pool.map(lambda index: recorder.record("worker", index=index), range(100)))
            self.assertEqual(sorted(event.sequence for event in events), list(range(1, 101)))
            resumed = RunRecorder(path, run_id="concurrent-run")
            self.assertEqual(resumed.record("resumed").sequence, 101)
            parsed = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(len(parsed), 101)
            self.assertEqual(len({item["sequence"] for item in parsed}), 101)

    def test_manifest_rejects_duplicate_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "report.txt"
            artifact.write_text("result", encoding="utf-8")
            with self.assertRaises(ValueError):
                build_artifact_manifest(root, [artifact, Path("report.txt")], run_id="r")


if __name__ == "__main__":
    unittest.main()
