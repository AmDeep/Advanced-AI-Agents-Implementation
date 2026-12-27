"""Role-based agent swarms and durable agent-to-agent coordination."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Callable

from .memory import PersistentMemory, MessageEnvelope
from .runtime import ModelProvider, Message


@dataclass(frozen=True)
class AgentTask:
    task_id: str
    objective: str
    role: str


@dataclass(frozen=True)
class AgentResult:
    task_id: str
    role: str
    output: str
    success: bool


class Agent:
    def __init__(
        self,
        name: str,
        role: str,
        provider: ModelProvider | None = None,
        *,
        handler: Callable[[AgentTask], str] | None = None,
    ) -> None:
        if not name.strip() or not role.strip():
            raise ValueError("agent name and role must be non-empty")
        if provider is None and handler is None:
            raise ValueError("agent requires a model provider or a deterministic handler")
        self.name, self.role, self.provider, self.handler = name, role, provider, handler

    def run(self, task: AgentTask) -> AgentResult:
        try:
            if self.handler is not None:
                output = self.handler(task).strip()
            else:
                prompt = (
                    f"Role: {self.role}\nTask objective: {task.objective}\n"
                    "Return a concise, testable contribution and identify assumptions."
                )
                assert self.provider is not None
                output = self.provider.complete([Message("user", prompt)], max_tokens=180).text.strip()
            return AgentResult(task.task_id, self.role, output, bool(output))
        except Exception as exc:
            return AgentResult(task.task_id, self.role, f"{type(exc).__name__}: {exc}", False)


class AgentSwarm:
    """Bounded parallel fan-out with deterministic result ordering."""

    def __init__(self, agents: list[Agent], *, max_workers: int = 4) -> None:
        if not agents:
            raise ValueError("A swarm requires at least one agent")
        if max_workers < 1:
            raise ValueError("max_workers must be positive")
        roles = [agent.role for agent in agents]
        if len(roles) != len(set(roles)):
            raise ValueError("agent roles must be unique in this role-routed swarm")
        self.agents = {agent.role: agent for agent in agents}
        self.max_workers = min(max_workers, len(agents))

    def execute(self, tasks: list[AgentTask]) -> list[AgentResult]:
        if not tasks:
            return []
        task_ids = [task.task_id for task in tasks]
        if any(not task_id.strip() for task_id in task_ids):
            raise ValueError("task ids must be non-empty")
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("task ids must be unique within a swarm run")
        output: dict[str, AgentResult] = {}
        futures = {}
        with ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="agentlab-worker") as pool:
            for task in tasks:
                agent = self.agents.get(task.role)
                if agent is None:
                    output[task.task_id] = AgentResult(task.task_id, task.role, "No agent registered for role", False)
                else:
                    futures[pool.submit(agent.run, task)] = task
            for future in as_completed(futures):
                task = futures[future]
                try:
                    output[task.task_id] = future.result()
                except Exception as exc:  # defensive boundary around unexpected worker faults
                    output[task.task_id] = AgentResult(task.task_id, task.role, f"{type(exc).__name__}: {exc}", False)
        return [output[task.task_id] for task in tasks]


class A2AMessageBus:
    """SQLite-backed at-least-once queue with leases and dead-letter handling.

    Message IDs are idempotency keys. A handler should use that ID as the
    idempotency key for any external side effect before acknowledging the message.
    """

    def __init__(self, memory: PersistentMemory, *, max_attempts: int = 3, lease_seconds: float = 30.0) -> None:
        if max_attempts < 1 or lease_seconds <= 0:
            raise ValueError("max_attempts and lease_seconds must be positive")
        self.memory = memory
        self.max_attempts = max_attempts
        self.lease_seconds = lease_seconds

    def send(self, message_id: str, sender: str, recipient: str, payload: dict[str, Any]) -> bool:
        return self.memory.enqueue_message(message_id, sender, recipient, payload)

    def claim(self, recipient: str, worker_id: str, *, limit: int = 10) -> list[MessageEnvelope]:
        return self.memory.claim_messages(
            recipient, worker_id, limit=limit, lease_seconds=self.lease_seconds,
            max_attempts=self.max_attempts,
        )

    def acknowledge(self, message_id: str, worker_id: str) -> bool:
        return self.memory.acknowledge(message_id, worker_id)

    def receive_envelopes(
        self,
        recipient: str,
        handler: Callable[[MessageEnvelope], None],
        *,
        worker_id: str = "local-worker",
        limit: int = 10,
    ) -> int:
        """Process full envelopes so handlers can use message IDs for idempotency."""
        processed = 0
        for envelope in self.claim(recipient, worker_id, limit=limit):
            try:
                handler(envelope)
            except Exception as exc:
                self.memory.fail_message(
                    envelope.message_id, worker_id, f"{type(exc).__name__}: {exc}",
                    max_attempts=self.max_attempts,
                )
                raise
            if self.acknowledge(envelope.message_id, worker_id):
                processed += 1
        return processed

    def receive(
        self,
        recipient: str,
        handler: Callable[[dict[str, Any]], None],
        *,
        worker_id: str = "local-worker",
        limit: int = 10,
    ) -> int:
        """Compatibility helper passing only payload; prefer receive_envelopes."""
        return self.receive_envelopes(
            recipient, lambda envelope: handler(envelope.payload),
            worker_id=worker_id, limit=limit,
        )
