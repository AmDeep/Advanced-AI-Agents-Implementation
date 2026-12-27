import unittest

from agentlab.cua import CUAAgent, MockDesktop
from agentlab.harness import AgentHarness
from agentlab.runtime import BudgetExceeded, DeterministicProvider, GroqProvider, Message
from agentlab.sandbox import ProcessSandbox


class RuntimeSandboxCUATests(unittest.TestCase):
    def test_message_rejects_invalid_role_and_content(self):
        with self.assertRaises(ValueError):
            Message("root", "bad role")
        with self.assertRaises(TypeError):
            Message("user", 42)  # type: ignore[arg-type]

    def test_deterministic_provider_requires_positive_output_budget(self):
        with self.assertRaises(ValueError):
            DeterministicProvider().complete([Message("user", "hello")], max_tokens=0)

    def test_groq_provider_requires_key_without_exposing_one(self):
        with self.assertRaises(Exception) as context:
            GroqProvider(api_key="")
        self.assertIn("GROQ_API_KEY", str(context.exception))

    def test_harness_tracks_remaining_tokens_and_can_reset(self):
        harness = AgentHarness(DeterministicProvider(), token_budget=500)
        result = harness.run("system", "hello", max_output_tokens=50)
        self.assertGreater(harness.spent_tokens, 0)
        self.assertLess(harness.remaining_tokens, 500)
        self.assertTrue(result.text)
        harness.reset()
        self.assertEqual(harness.spent_tokens, 0)
        self.assertEqual(harness.trace.events, [])

    def test_harness_rejects_nonpositive_output_budget(self):
        harness = AgentHarness(DeterministicProvider())
        with self.assertRaises(ValueError):
            harness.run("system", "task", max_output_tokens=0)

    def test_process_sandbox_applies_best_effort_limits_and_captures_output(self):
        result = ProcessSandbox(timeout_seconds=3).run_python("print(6 * 7)")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "42")
        self.assertEqual(result.resource_limits_applied, True if __import__("os").name == "posix" else False)

    def test_process_sandbox_bounds_output(self):
        result = ProcessSandbox(timeout_seconds=3, max_output_chars=100, max_output_bytes=4096).run_python("print('x' * 10000)")
        self.assertLessEqual(len(result.stdout), 100)

    def test_process_sandbox_rejects_oversized_source(self):
        with self.assertRaises(ValueError):
            ProcessSandbox().run_python("x" * 20_001)

    def test_cua_rejects_unknown_fields_and_duplicate_action_id(self):
        desktop = MockDesktop()
        self.assertFalse(desktop.act({"type": "click", "target": "Open report", "script": "bad"})["ok"])
        self.assertTrue(desktop.act({"type": "click", "target": "Open report", "action_id": "once"})["ok"])
        self.assertFalse(desktop.act({"type": "click", "target": "Search", "action_id": "once"})["ok"])

    def test_cua_rejects_non_string_targets_without_crashing(self):
        desktop = MockDesktop()
        self.assertFalse(desktop.act({"type": "click", "target": {"selector": "*"}})["ok"])
        self.assertFalse(desktop.act({"type": "click", "target": "Open report", "action_id": "x" * 129})["ok"])

    def test_sandbox_independently_bounds_byte_output(self):
        result = ProcessSandbox(timeout_seconds=3, max_output_chars=5000, max_output_bytes=2048).run_python("print('x' * 10000)")
        self.assertTrue(result.output_truncated)
        self.assertIn("output limit", result.stdout)

    def test_cua_bounds_text_and_action_steps(self):
        desktop = MockDesktop()
        self.assertFalse(desktop.act({"type": "type", "target": "Search", "text": "x" * 121})["ok"])
        result = CUAAgent(desktop, max_steps=2, max_actions=1).run_open_report()
        self.assertTrue(result["success"])
        self.assertLessEqual(result["actions"], 1)


if __name__ == "__main__":
    unittest.main()
