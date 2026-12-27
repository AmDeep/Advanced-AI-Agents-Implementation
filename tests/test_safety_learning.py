import tempfile
import unittest
from pathlib import Path

from agentlab.cua import CUAAgent, MockDesktop
from agentlab.sandbox import ProcessSandbox
from agentlab.learning import ContinualLearner, run_synthetic_grpo
from agentlab.distillation import distill_repeated_patterns
from agentlab.memory import PersistentMemory


class SafetyLearningTests(unittest.TestCase):
    def test_cua_finishes_mock_task(self):
        result = CUAAgent(MockDesktop()).run_open_report()
        self.assertTrue(result["success"])
        self.assertEqual(result["final_observation"]["title"], "Report Preview")

    def test_cua_rejects_unlisted_action(self):
        desktop = MockDesktop()
        result = desktop.act({"type": "delete", "target": "all files"})
        self.assertFalse(result["ok"])

    def test_sandbox_runs_snippet(self):
        result = ProcessSandbox().run_python("print(6 * 7)")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "42")

    def test_sandbox_times_out(self):
        result = ProcessSandbox(timeout_seconds=0.1).run_python("while True: pass")
        self.assertTrue(result.timed_out)

    def test_grpo_increases_correct_action_probability(self):
        result = run_synthetic_grpo(steps=10)
        self.assertTrue(result["correct_action_probability_increased"])

    def test_continual_learning_replay(self):
        learner = ContinualLearner(replay_capacity=2)
        learner.learn("task-a", "A")
        learner.learn("task-b", "B")
        learner.learn("task-c", "C")
        result = learner.evaluate_retention({"task-a": "A", "task-b": "B"})
        self.assertEqual(result["retention"], 1.0)
        self.assertEqual(result["replay_size"], 2)

    def test_memory_distillation_needs_repeated_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = PersistentMemory(Path(directory) / "memory.sqlite3")
            memory.add("s1", "validate every tool output")
            memory.add("s2", "validate every tool output")
            facts = distill_repeated_patterns(memory, minimum_frequency=2)
            self.assertEqual(len(facts), 1)
            self.assertTrue(facts[0].requires_human_review)


if __name__ == "__main__":
    unittest.main()
