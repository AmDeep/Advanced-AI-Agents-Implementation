import unittest

from agentlab.context import ContextItem, ContextManager
from agentlab.factory import SoftwareFactory
from agentlab.graph import Edge, GraphWorkflow, Node
from agentlab.specs import AcceptanceCriterion, ProjectBrief
from agentlab.scaling import best_of_n
from agentlab.reliability import Checkpoint, CircuitBreaker, IdempotencyLedger, retry, CircuitOpen


class FactoryGraphContextTests(unittest.TestCase):
    def test_factory_build_passes_gates(self):
        brief = ProjectBrief("summary", "Summarize non-empty integer lists with count, sum, and average.", (), (AcceptanceCriterion("A1", "count and mean"),))
        result = SoftwareFactory().build_counter_artifact(brief)
        self.assertTrue(result.accepted)
        self.assertTrue(result.compile_ok)
        self.assertTrue(result.execution_ok)

    def test_graph_loop_terminates(self):
        def step(state):
            state["n"] = state.get("n", 0) + 1
            return state
        graph = GraphWorkflow([Node("loop", step)], [Edge("loop", "loop")], max_steps=8)
        result = graph.run("loop", stop=lambda state: state["n"] == 3)
        self.assertTrue(result["terminated"])
        self.assertEqual(len(result["trace"]), 3)

    def test_context_protects_required_items(self):
        result = ContextManager().compact([ContextItem("goal", "must keep goal", 100, True), ContextItem("low", "optional background", 1)], token_budget=8)
        self.assertIn("goal", result.included_ids)
        self.assertIn("low", result.omitted_ids)

    def test_context_fails_when_protected_items_over_budget(self):
        with self.assertRaises(ValueError):
            ContextManager().compact([ContextItem("must", "a very long protected requirement", 1, True)], token_budget=1)

    def test_context_serialized_output_respects_budget(self):
        result = ContextManager().compact([ContextItem("goal", "must keep goal", 100, True), ContextItem("detail", "optional details", 50)], token_budget=12)
        self.assertLessEqual(result.estimated_tokens, result.budget)

    def test_best_of_n_selects_verified_candidate_with_budget(self):
        result = best_of_n(["bad", "good", "extra"], lambda p, i: p, lambda p: 1.0 if p == "good" else 0.1, budget=2)
        self.assertEqual(result.selected.answer, "good")
        self.assertEqual(result.total_cost, 2)

    def test_idempotency_and_checkpoint(self):
        ledger = IdempotencyLedger()
        calls = {"n": 0}
        action = lambda: calls.__setitem__("n", calls["n"] + 1) or calls["n"]
        self.assertEqual(ledger.run_once("x", action), ledger.run_once("x", action))
        self.assertEqual(calls["n"], 1)
        checkpoint = Checkpoint([], {})
        checkpoint.mark("phase-1", cursor=10)
        self.assertFalse(checkpoint.should_run("phase-1"))

    def test_retry_and_circuit_breaker(self):
        calls = {"n": 0}
        def flaky():
            calls["n"] += 1
            if calls["n"] < 2:
                raise OSError("temporary")
            return "ok"
        self.assertEqual(retry(flaky, attempts=2), "ok")
        breaker = CircuitBreaker(failure_threshold=1)
        with self.assertRaises(OSError):
            breaker.call(lambda: (_ for _ in ()).throw(OSError("down")))
        with self.assertRaises(CircuitOpen):
            breaker.call(lambda: "never")


if __name__ == "__main__":
    unittest.main()
