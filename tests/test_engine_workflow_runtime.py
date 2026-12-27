from __future__ import annotations

from pathlib import Path
import tempfile
import threading
import unittest

from agentlab.engine import (
    ActionApprovalAuthority, ActionPolicy, ActionRisk, RetryPolicy,
    SQLiteEventJournal, StepDefinition, ToolBroker, ToolDefinition,
    WorkflowDefinition, WorkflowEngine, WorkflowValidationError,
)


class WorkflowRuntimeTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.journal = SQLiteEventJournal(Path(self.temp.name) / "journal.sqlite3")
        self.engine = WorkflowEngine(self.journal, sleep=lambda _: None)

    def test_dag_parallel_branches_and_join(self):
        barrier = threading.Barrier(2)
        seen = []
        def branch(context):
            barrier.wait(timeout=2)
            seen.append(context.step_name)
            return {"value": context.step_name}
        workflow = WorkflowDefinition("parallel", "1", (
            StepDefinition("root", lambda c: {"seed": 1}),
            StepDefinition("left", branch, ("root",)),
            StepDefinition("right", branch, ("root",)),
            StepDefinition("join", lambda c: {"both": sorted([c.output("left")["value"], c.output("right")["value"]])}, ("left", "right")),
        ), max_parallel_steps=2)
        result = self.engine.run(workflow, {}, workflow_id="parallel-1")
        self.assertEqual(result.status, "completed")
        self.assertEqual(set(seen), {"left", "right"})
        self.assertEqual(result.outputs["join"]["both"], ["left", "right"])
        self.assertTrue(self.journal.verify("parallel-1")["valid"])

    def test_retry_and_failure_are_recorded(self):
        calls = {"n": 0}
        def flaky(_):
            calls["n"] += 1
            if calls["n"] < 3:
                raise OSError("temporary")
            return {"ok": True}
        workflow = WorkflowDefinition("retry", "1", (
            StepDefinition("flaky", flaky, retry=RetryPolicy(max_attempts=3, retry_exceptions=(OSError,))),
        ))
        result = self.engine.run(workflow, {}, workflow_id="retry-1")
        self.assertEqual(result.status, "completed")
        self.assertEqual(calls["n"], 3)
        self.assertEqual(sum(e.event_type == "step_attempt_failed" for e in self.journal.events("retry-1")), 2)

    def test_resume_only_replays_same_workflow_id(self):
        calls = {"n": 0}
        def work(_):
            calls["n"] += 1
            return {"count": calls["n"]}
        workflow = WorkflowDefinition("resume", "1", (StepDefinition("work", work),))
        first = self.engine.run(workflow, {"x": 1}, workflow_id="same-id")
        second = self.engine.run(workflow, {"x": 1}, workflow_id="same-id")
        third = self.engine.run(workflow, {"x": 1}, workflow_id="different-id")
        self.assertEqual(first.outputs["work"], {"count": 1})
        self.assertEqual(second.outputs["work"], {"count": 1})
        self.assertEqual(third.outputs["work"], {"count": 2})
        self.assertEqual(calls["n"], 2)

    def test_compensation_runs_in_reverse_order_after_failure(self):
        compensated = []
        def compensate(name):
            return lambda context, output: compensated.append(name) or {"undone": name}
        workflow = WorkflowDefinition("saga", "1", (
            StepDefinition("reserve", lambda c: {"reservation": "r1"}, compensator=compensate("reserve")),
            StepDefinition("charge", lambda c: {"charge": "c1"}, ("reserve",), compensator=compensate("charge")),
            StepDefinition("ship", lambda c: (_ for _ in ()).throw(RuntimeError("carrier unavailable")), ("charge",)),
        ))
        result = self.engine.run(workflow, {}, workflow_id="saga-1")
        self.assertEqual(result.status, "failed")
        self.assertEqual(compensated, ["charge", "reserve"])
        # Replaying the same failed run must not compensate completed actions twice.
        self.engine.run(workflow, {}, workflow_id="saga-1")
        self.assertEqual(compensated, ["charge", "reserve"])

    def test_cycle_rejected_before_execution(self):
        workflow = WorkflowDefinition("cycle", "1", (
            StepDefinition("a", lambda c: {}, ("b",)),
            StepDefinition("b", lambda c: {}, ("a",)),
        ))
        with self.assertRaises(WorkflowValidationError):
            self.engine.run(workflow, {})

    def test_workflow_id_is_bound_to_contract_and_input_hash(self):
        workflow = WorkflowDefinition("bound", "1", (StepDefinition("work", lambda c: {"x": c.input["x"]}),))
        self.engine.run(workflow, {"x": 1}, workflow_id="bound-id")
        with self.assertRaisesRegex(ValueError, "different workflow contract or input"):
            self.engine.run(workflow, {"x": 2}, workflow_id="bound-id")

    def test_step_context_exposes_journal_scoped_run_directory(self):
        observed = {}
        workflow = WorkflowDefinition("run-directory", "1", (
            StepDefinition("inspect", lambda context: observed.update({
                "run_directory": str(context.run_directory),
                "exists": context.run_directory.is_dir(),
            }) or {"ready": True}),
        ))
        result = self.engine.run(workflow, {}, workflow_id="run-directory-1")
        self.assertEqual(result.status, "completed")
        self.assertEqual(Path(observed["run_directory"]), Path(self.temp.name))
        self.assertTrue(observed["exists"])

    def test_step_input_isolated_from_handler_mutation(self):
        workflow = WorkflowDefinition("input-copy", "1", (
            StepDefinition("mutate", lambda c: c.input["values"].append(99) or {"mutated": True}),
            StepDefinition("read", lambda c: {"values": c.input["values"]}, ("mutate",)),
        ))
        result = self.engine.run(workflow, {"values": [1, 2]}, workflow_id="input-copy-1")
        self.assertEqual(result.outputs["read"]["values"], [1, 2])


class ToolApprovalTests(unittest.TestCase):
    def setUp(self):
        self.authority = ActionApprovalAuthority(b"test-key-with-at-least-thirty-two-bytes!!")
        self.state = {"replicas": 2}
        self.broker = ToolBroker(ActionPolicy(
            allowed_tools=frozenset({"scale"}),
            approval_required_risks=frozenset({ActionRisk.DESTRUCTIVE}),
        ), approval_authority=self.authority)
        self.broker.register(ToolDefinition(
            "scale", ActionRisk.DESTRUCTIVE, ("replicas",), {"replicas": int}, self._scale,
        ))

    def _scale(self, replicas: int):
        self.state["replicas"] = replicas
        return dict(self.state)

    def test_action_requires_exact_argument_approval(self):
        self.assertEqual(self.broker.execute("scale", {"replicas": 3})["decision"], "require_approval")
        approval = self.authority.issue("scale", {"replicas": 3}, subject="operator:alice")
        self.assertEqual(self.broker.execute("scale", {"replicas": 4}, approval=approval)["decision"], "require_approval")
        self.assertTrue(self.broker.execute("scale", {"replicas": 3}, approval=approval)["ok"])

    def test_approval_is_one_time_in_this_broker(self):
        approval = self.authority.issue("scale", {"replicas": 5}, subject="operator:bob")
        first = self.broker.execute("scale", {"replicas": 5}, approval=approval)
        second = self.broker.execute("scale", {"replicas": 5}, approval=approval)
        self.assertTrue(first["ok"])
        self.assertEqual(second["decision"], "deny")


if __name__ == "__main__":
    unittest.main()

class RegistryAndProviderTests(unittest.TestCase):
    def test_agent_registry_concurrency_slots_are_leased_and_released(self):
        from agentlab.engine import AgentDescriptor, AgentRegistry
        registry = AgentRegistry()
        registry.register(AgentDescriptor("agent-a", "Agent A", frozenset({"review", "policy"}), "reviewer", max_concurrency=1))
        with registry.acquire({"review", "policy"}) as agent:
            self.assertEqual(agent.agent_id, "agent-a")
            self.assertEqual(registry.active_leases("agent-a"), 1)
            self.assertEqual(registry.discover({"review"}), [])
            with self.assertRaises(LookupError):
                registry.acquire({"review", "policy"})
        self.assertEqual(registry.active_leases("agent-a"), 0)

    def test_provider_fallback_records_attempt_trace(self):
        from agentlab.engine import FallbackProvider
        from agentlab.runtime import Completion, Message, ModelError
        class Broken:
            name = "broken"
            def complete(self, messages, *, max_tokens=256):
                raise ModelError("offline")
        class Good:
            name = "good"
            def complete(self, messages, *, max_tokens=256):
                return Completion("ok", "fake", 2, 1, "test")
        chain = FallbackProvider([Broken(), Good()])
        result = chain.complete([Message("user", "hello")], max_tokens=8)
        self.assertEqual(result.text, "ok")
        self.assertEqual([item["decision"] for item in chain.last_trace], ["fallback", "success"])

    def test_budgeted_provider_serializes_accounting_and_rejects_invalid_rates(self):
        from agentlab.engine import BudgetedProvider
        from agentlab.runtime import Completion, Message, BudgetExceeded
        class Local:
            name = "local"
            def complete(self, messages, *, max_tokens=256):
                return Completion("ok", "fake", 5, 2, "test")
        with self.assertRaises(ValueError):
            BudgetedProvider(Local(), token_budget=100, input_cost_per_million=float("nan"))
        budget = BudgetedProvider(Local(), token_budget=8)
        budget.complete([Message("user", "a short prompt")], max_tokens=4)
        self.assertEqual(budget.usage()["total_tokens"], 7)
        with self.assertRaises(BudgetExceeded):
            budget.complete([Message("user", "another prompt")], max_tokens=4)


class TelemetrySinkTests(unittest.TestCase):
    def test_jsonl_and_memory_sinks_receive_ordered_redacted_events(self):
        import json
        from agentlab.engine import JsonlEventSink, MemoryEventSink
        with tempfile.TemporaryDirectory() as temp:
            journal = SQLiteEventJournal(Path(temp) / "journal.sqlite3")
            memory = MemoryEventSink()
            jsonl = JsonlEventSink(Path(temp) / "telemetry/events.jsonl")
            engine = WorkflowEngine(journal, sleep=lambda _: None, telemetry_sinks=(memory, jsonl))
            synthetic_secret = "gsk_" + "1234567890abcdefghijk"
            workflow = WorkflowDefinition("telemetry", "1", (
                StepDefinition("work", lambda c: {"status": "ok", "debug": synthetic_secret}),
            ))
            result = engine.run(workflow, {}, workflow_id="telemetry-1")
            self.assertEqual(result.status, "failed")
            self.assertIn("credential-like secret", result.errors["work"])
            # A direct journal event with a secret-like value is redacted before persistence/fan-out.
            event = journal.append("redaction-test", "probe", {"value": synthetic_secret})
            memory.publish(event)
            jsonl.publish(event)
            rows = [json.loads(line) for line in (Path(temp) / "telemetry/events.jsonl").read_text().splitlines()]
            rendered = json.dumps(rows) + json.dumps([item.to_dict() for item in journal.events("redaction-test")])
            self.assertNotIn(synthetic_secret, rendered)
            self.assertIn("[REDACTED_GROQ_KEY]", rendered)
            workflow_sequences = [row["sequence"] for row in rows if row["workflow_id"] == "telemetry-1"]
            self.assertEqual(workflow_sequences, list(range(1, len(workflow_sequences) + 1)))

    def test_telemetry_sink_failure_does_not_fail_business_workflow(self):
        class BrokenSink:
            def publish(self, event):
                raise OSError("collector unavailable")
        with tempfile.TemporaryDirectory() as temp:
            journal = SQLiteEventJournal(Path(temp) / "journal.sqlite3")
            engine = WorkflowEngine(journal, sleep=lambda _: None, telemetry_sinks=(BrokenSink(),))
            workflow = WorkflowDefinition("telemetry-fail-open", "1", (
                StepDefinition("work", lambda c: {"ok": True}),
            ))
            result = engine.run(workflow, {}, workflow_id="telemetry-fail-open")
            self.assertEqual(result.status, "completed")
            self.assertGreater(len(engine.telemetry_failures), 0)
            self.assertEqual(journal.verify("telemetry-fail-open")["valid"], True)

    def test_composite_sink_reports_each_failed_exporter(self):
        from agentlab.engine import CompositeEventSink, MemoryEventSink
        class Broken:
            def publish(self, event):
                raise OSError("unavailable")
        with tempfile.TemporaryDirectory() as temp:
            journal = SQLiteEventJournal(Path(temp) / "journal.sqlite3")
            memory = MemoryEventSink()
            engine = WorkflowEngine(
                journal, telemetry_sinks=(CompositeEventSink((memory, Broken())),), sleep=lambda _: None
            )
            workflow = WorkflowDefinition("composite", "1", (StepDefinition("work", lambda c: {"ok": True}),))
            result = engine.run(workflow, {}, workflow_id="composite-1")
            self.assertEqual(result.status, "completed")
            self.assertEqual(len(memory.records), result.event_count)
            self.assertEqual(len(engine.telemetry_failures), result.event_count)

    def test_opentelemetry_sink_uses_injected_logs_api(self):
        from agentlab.engine import OpenTelemetryLogSink
        class FakeLogger:
            def __init__(self): self.rows = []
            def emit(self, **kwargs): self.rows.append(kwargs)
        logger = FakeLogger()
        sink = OpenTelemetryLogSink(logger)
        with tempfile.TemporaryDirectory() as temp:
            journal = SQLiteEventJournal(Path(temp) / "journal.sqlite3")
            event = journal.append("otel-test", "workflow_started", {"name": "sample"})
            sink.publish(event)
            self.assertEqual(logger.rows[0]["body"], "agentlab.workflow_started")
            self.assertEqual(logger.rows[0]["attributes"]["agentlab.workflow_id"], "otel-test")
