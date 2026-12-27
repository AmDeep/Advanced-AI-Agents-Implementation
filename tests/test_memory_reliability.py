import sqlite3
from contextlib import closing
import tempfile
import time
import unittest
from pathlib import Path

from agentlab.memory import PersistentMemory
from agentlab.orchestration import A2AMessageBus
from agentlab.reliability import (
    RetryPolicy, SQLiteCheckpointStore, SQLiteIdempotencyLedger, retry_with_policy,
)


class MemoryReliabilityTests(unittest.TestCase):
    def test_expired_lease_is_reclaimed_and_wrong_worker_cannot_ack(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = PersistentMemory(Path(directory) / "queue.sqlite3")
            bus = A2AMessageBus(memory, lease_seconds=0.02)
            bus.send("m-1", "planner", "worker", {"step": 1})
            first = bus.claim("worker", "worker-a")
            self.assertEqual(len(first), 1)
            self.assertFalse(memory.acknowledge("m-1", "worker-b"))
            self.assertEqual(bus.claim("worker", "worker-b"), [])
            time.sleep(0.03)
            second = bus.claim("worker", "worker-b")
            self.assertEqual(len(second), 1)
            self.assertEqual(second[0].attempt_count, 2)
            self.assertTrue(bus.acknowledge("m-1", "worker-b"))
            self.assertEqual(memory.message_status("m-1")["status"], "processed")

    def test_expired_lease_after_retry_budget_moves_to_dead_letter(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = PersistentMemory(Path(directory) / "queue.sqlite3")
            bus = A2AMessageBus(memory, max_attempts=1, lease_seconds=0.02)
            bus.send("m-lost", "planner", "worker", {"step": 1})
            self.assertEqual(len(bus.claim("worker", "worker-a")), 1)
            time.sleep(0.03)
            self.assertEqual(bus.claim("worker", "worker-b"), [])
            self.assertEqual(memory.message_status("m-lost")["status"], "dead-letter")

    def test_message_id_cannot_be_reused_for_different_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = PersistentMemory(Path(directory) / "queue.sqlite3")
            bus = A2AMessageBus(memory)
            self.assertTrue(bus.send("stable-id", "a", "b", {"value": 1}))
            self.assertFalse(bus.send("stable-id", "a", "b", {"value": 1}))
            with self.assertRaises(ValueError):
                bus.send("stable-id", "a", "b", {"value": 2})

    def test_envelope_handler_receives_message_id_for_idempotency(self):
        with tempfile.TemporaryDirectory() as directory:
            bus = A2AMessageBus(PersistentMemory(Path(directory) / "queue.sqlite3"))
            bus.send("m-envelope", "planner", "worker", {"operation": "write"})
            seen = []
            self.assertEqual(bus.receive_envelopes("worker", seen.append), 1)
            self.assertEqual(seen[0].message_id, "m-envelope")
            self.assertEqual(seen[0].payload, {"operation": "write"})

    def test_handler_failures_retry_then_dead_letter(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = PersistentMemory(Path(directory) / "queue.sqlite3")
            bus = A2AMessageBus(memory, max_attempts=2)
            bus.send("m-fail", "a", "b", {"work": "fail"})
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    bus.receive("b", lambda _payload: (_ for _ in ()).throw(RuntimeError("handler failure")))
            self.assertEqual(memory.message_status("m-fail")["status"], "dead-letter")
            self.assertEqual(memory.dead_letters("b")[0]["message_id"], "m-fail")

    def test_sqlite_migration_from_old_message_table(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "old.sqlite3"
            with closing(sqlite3.connect(path)) as db:
                with db:
                    db.execute("CREATE TABLE messages(message_id TEXT PRIMARY KEY, sender TEXT NOT NULL, recipient TEXT NOT NULL, payload_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', created_at REAL NOT NULL)")
            memory = PersistentMemory(path)
            with memory._connect() as db:
                self.assertIn("lease_owner", {row["name"] for row in db.execute("PRAGMA table_info(messages)")})
            self.assertTrue(memory.enqueue_message("new", "a", "b", {}))

    def test_session_memory_can_be_deleted(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = PersistentMemory(Path(directory) / "memory.sqlite3")
            memory.add("session-a", "fact")
            memory.add("session-b", "other")
            self.assertEqual(memory.delete_session("session-a"), 1)
            self.assertEqual(memory.recent("session-a"), [])
            self.assertEqual(len(memory.recent("session-b")), 1)

    def test_durable_checkpoint_survives_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoints.sqlite3"
            first = SQLiteCheckpointStore(path)
            first.mark("workflow-1", "step-2", {"cursor": 42, "done": True})
            second = SQLiteCheckpointStore(path)
            self.assertTrue(second.completed("workflow-1", "step-2"))
            self.assertEqual(second.load("workflow-1", "step-2"), {"cursor": 42, "done": True})

    def test_durable_idempotency_returns_stored_result(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.sqlite3"
            counter = {"value": 0}
            first = SQLiteIdempotencyLedger(path)
            result1 = first.run_once("payment-1", lambda: counter.__setitem__("value", counter["value"] + 1) or {"receipt": "R-1"})
            second = SQLiteIdempotencyLedger(path)
            result2 = second.run_once("payment-1", lambda: counter.__setitem__("value", counter["value"] + 1) or {"receipt": "R-2"})
            self.assertEqual(result1, {"receipt": "R-1"})
            self.assertEqual(result2, result1)
            self.assertEqual(counter["value"], 1)

    def test_retry_policy_filters_permanent_errors(self):
        counter = {"n": 0}
        def transient():
            counter["n"] += 1
            if counter["n"] < 2:
                raise OSError("temporary")
            return "ok"
        self.assertEqual(retry_with_policy(transient, RetryPolicy(max_attempts=3)), "ok")
        with self.assertRaises(ValueError):
            retry_with_policy(lambda: (_ for _ in ()).throw(ValueError("permanent")), RetryPolicy(max_attempts=3))

    def test_stale_running_idempotency_requires_operator_reconciliation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.sqlite3"
            ledger = SQLiteIdempotencyLedger(path)
            with self.assertRaises(RuntimeError):
                ledger.run_once("abandoned", lambda: (_ for _ in ()).throw(RuntimeError("crash")))
            # Simulate a process crash after it has claimed the key but before it
            # could update the row to failed/completed.
            with closing(sqlite3.connect(path)) as db:
                db.execute("UPDATE idempotency SET status='running', updated_at=? WHERE key=?", (time.time() - 60, "abandoned"))
                db.commit()
            with self.assertRaises(PermissionError):
                ledger.recover_stale("abandoned", older_than_seconds=30)
            self.assertTrue(ledger.recover_stale("abandoned", older_than_seconds=30, operator_confirmed=True))
            self.assertEqual(ledger.inspect("abandoned")["status"], "failed")
            self.assertEqual(ledger.run_once("abandoned", lambda: {"reconciled": True}), {"reconciled": True})

    def test_retry_policy_rejects_nonfinite_and_invalid_types(self):
        with self.assertRaises(ValueError):
            RetryPolicy(base_delay_seconds=float("nan"))
        with self.assertRaises(ValueError):
            RetryPolicy(retry_on=(str,))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
