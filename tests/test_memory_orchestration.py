import tempfile
import unittest
from pathlib import Path

from agentlab.memory import PersistentMemory, PersistentAgent
from agentlab.orchestration import A2AMessageBus, Agent, AgentSwarm, AgentTask
from agentlab.runtime import DeterministicProvider


class MemoryOrchestrationTests(unittest.TestCase):
    def test_memory_survives_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.sqlite3"
            PersistentMemory(path).add("session-a", "durable fact")
            records = PersistentMemory(path).recent("session-a")
            self.assertEqual(records[0].content, "durable fact")

    def test_persistent_agent_reuses_memory_after_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "persistent-agent.sqlite3"
            provider = DeterministicProvider()
            PersistentAgent("agent-1", PersistentMemory(path), provider).run("s-1", "Remember: validate tool output before acting.")
            second = PersistentAgent("agent-1", PersistentMemory(path), provider).run("s-1", "What rule should I follow?")
            self.assertGreater(second["memory_records_used"], 0)
            self.assertIn("validate tool output", second["response"].lower())

    def test_a2a_message_is_idempotent_and_acknowledged(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = PersistentMemory(Path(directory) / "bus.sqlite3")
            bus = A2AMessageBus(memory)
            self.assertTrue(bus.send("m-1", "a", "b", {"task": "check"}))
            self.assertFalse(bus.send("m-1", "a", "b", {"task": "check"}))
            seen = []
            self.assertEqual(bus.receive("b", seen.append), 1)
            self.assertEqual(seen, [{"task": "check"}])
            self.assertEqual(bus.receive("b", seen.append), 0)

    def test_swarm_preserves_input_order(self):
        provider = DeterministicProvider()
        swarm = AgentSwarm([Agent("a", "researcher", provider), Agent("b", "critic", provider)], max_workers=2)
        results = swarm.execute([AgentTask("1", "first", "researcher"), AgentTask("2", "second", "critic")])
        self.assertEqual([r.task_id for r in results], ["1", "2"])
        self.assertTrue(all(r.success for r in results))


if __name__ == "__main__":
    unittest.main()
