import unittest

from agentlab.runtime import DeterministicProvider, Message, estimate_tokens, BudgetExceeded
from agentlab.harness import AgentHarness
from agentlab.routing import ModelProfile, ModelRouter


class RuntimeTests(unittest.TestCase):
    def test_deterministic_provider_returns_completion(self):
        result = DeterministicProvider().complete([Message("user", "hello")])
        self.assertIn("Hello", result.text)
        self.assertEqual(result.provider, "deterministic")
        self.assertGreater(result.output_tokens, 0)

    def test_token_estimator_empty_and_nonempty(self):
        self.assertEqual(estimate_tokens(""), 0)
        self.assertEqual(estimate_tokens("abcd"), 1)
        self.assertGreater(estimate_tokens("a" * 20), 1)

    def test_harness_rejects_before_provider_call(self):
        harness = AgentHarness(DeterministicProvider(), token_budget=2)
        with self.assertRaises(BudgetExceeded):
            harness.run("system prompt", "long user request", max_output_tokens=40)
        self.assertEqual(harness.spent_tokens, 0)
        self.assertEqual(harness.trace.events[-1]["event"], "budget_rejected")

    def test_router_prefers_capable_affordable_profile(self):
        provider = DeterministicProvider()
        profiles = [
            ModelProfile("general", provider, frozenset({"general"}), 0.1, 0.1, 50, 1000),
            ModelProfile("reasoner", provider, frozenset({"general", "reasoning"}), 0.2, 0.2, 100, 2000),
        ]
        router = ModelRouter(profiles, max_cost_usd=0.01)
        profile, decision = router.choose("verify proof", [Message("user", "check this invariant")], max_output_tokens=20)
        self.assertEqual(profile.name, "reasoner")
        self.assertEqual(decision.selected_model, "reasoner")

    def test_router_rejects_nonfinite_prices_and_invalid_messages(self):
        provider = DeterministicProvider()
        with self.assertRaises(ValueError):
            ModelRouter([ModelProfile("bad", provider, frozenset({"general"}), float("nan"), 0, 1, 100)])
        router = ModelRouter([ModelProfile("ok", provider, frozenset({"general"}), 0, 0, 1, 100)])
        with self.assertRaises(ValueError):
            router.choose("", [Message("user", "hello")])
        with self.assertRaises(ValueError):
            router.choose("hello", [])
        with self.assertRaises(ValueError):
            router.choose("hello", [Message("user", "hello")], max_output_tokens=True)

    def test_router_rejects_provider_that_does_not_return_completion(self):
        class BrokenProvider:
            def complete(self, messages, *, max_tokens=256):
                return "not a Completion"
        router = ModelRouter([ModelProfile("broken", BrokenProvider(), frozenset({"general"}), 0, 0, 1, 1000)])
        with self.assertRaises(TypeError):
            router.complete("hello", [Message("user", "hello")])


if __name__ == "__main__":
    unittest.main()
