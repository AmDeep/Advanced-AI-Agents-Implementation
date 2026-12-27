"""Capability discovery and concurrency-aware specialist leases."""
from __future__ import annotations

from dataclasses import dataclass
import re
import threading
from typing import Iterable


@dataclass(frozen=True)
class AgentDescriptor:
    agent_id: str
    name: str
    capabilities: frozenset[str]
    description: str
    version: str = "1.0.0"
    max_concurrency: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.agent_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", self.agent_id):
            raise ValueError("agent_id contains unsupported characters")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("agent name is required")
        if not isinstance(self.capabilities, frozenset) or not self.capabilities or any(
            not isinstance(item, str) or not item.strip() for item in self.capabilities
        ):
            raise ValueError("agent must declare non-empty string capabilities")
        if not isinstance(self.description, str):
            raise TypeError("description must be a string")
        if not isinstance(self.version, str) or not self.version.strip():
            raise ValueError("agent version is required")
        if isinstance(self.max_concurrency, bool) or not isinstance(self.max_concurrency, int) or self.max_concurrency < 1:
            raise ValueError("max_concurrency must be a positive integer")


class AgentLease:
    """Context-managed local concurrency reservation for one specialist."""

    def __init__(self, registry: "AgentRegistry", descriptor: AgentDescriptor) -> None:
        self.registry, self.descriptor, self._released = registry, descriptor, False

    def __enter__(self) -> AgentDescriptor:
        return self.descriptor

    def release(self) -> None:
        if not self._released:
            self.registry.release(self.descriptor.agent_id)
            self._released = True

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


class AgentRegistry:
    """In-process descriptor registry with F1 capability ranking and slot leases."""

    def __init__(self) -> None:
        self._agents: dict[str, AgentDescriptor] = {}
        self._active: dict[str, int] = {}
        self._lock = threading.RLock()

    def register(self, descriptor: AgentDescriptor) -> None:
        if not isinstance(descriptor, AgentDescriptor):
            raise TypeError("descriptor must be an AgentDescriptor")
        with self._lock:
            if descriptor.agent_id in self._agents:
                raise ValueError(f"agent already registered: {descriptor.agent_id}")
            self._agents[descriptor.agent_id] = descriptor
            self._active[descriptor.agent_id] = 0

    def unregister(self, agent_id: str) -> None:
        with self._lock:
            if self._active.get(agent_id, 0):
                raise RuntimeError(f"cannot unregister agent with active leases: {agent_id}")
            self._agents.pop(agent_id, None)
            self._active.pop(agent_id, None)

    def discover(
        self, required: Iterable[str], *, limit: int = 10, require_all: bool = False,
        available_only: bool = True,
    ) -> list[AgentDescriptor]:
        if isinstance(required, str):
            raise TypeError("required capabilities must be an iterable of names, not one string")
        required_set = frozenset(required)
        if not required_set or any(not isinstance(item, str) or not item.strip() for item in required_set):
            raise ValueError("required capabilities must be non-empty strings")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        ranked = []
        with self._lock:
            for descriptor in self._agents.values():
                if available_only and self._active[descriptor.agent_id] >= descriptor.max_concurrency:
                    continue
                overlap = len(required_set & descriptor.capabilities)
                if not overlap or (require_all and overlap != len(required_set)):
                    continue
                recall = overlap / len(required_set)
                precision = overlap / len(descriptor.capabilities)
                score = 2 * precision * recall / (precision + recall) if precision + recall else 0
                ranked.append((score, descriptor.agent_id, descriptor))
        ranked.sort(key=lambda item: (-item[0], item[1]))
        return [item[2] for item in ranked[:limit]]

    def acquire(self, required: Iterable[str], *, require_all: bool = True) -> AgentLease:
        if isinstance(required, str):
            raise TypeError("required capabilities must be an iterable of names, not one string")
        required_set = frozenset(required)
        if not required_set:
            raise ValueError("required capabilities must be non-empty")
        with self._lock:
            candidates = self.discover(required_set, require_all=require_all, available_only=True)
            if not candidates:
                raise LookupError(f"no available agent satisfies capabilities: {sorted(required_set)}")
            chosen = candidates[0]
            # Recheck and increment while holding the same re-entrant lock.
            if self._active[chosen.agent_id] >= chosen.max_concurrency:
                raise RuntimeError("agent capacity changed while acquiring lease")
            self._active[chosen.agent_id] += 1
            return AgentLease(self, chosen)

    def release(self, agent_id: str) -> None:
        with self._lock:
            if agent_id not in self._active or self._active[agent_id] < 1:
                raise RuntimeError(f"no active lease to release for {agent_id}")
            self._active[agent_id] -= 1

    def list(self) -> list[AgentDescriptor]:
        with self._lock:
            return sorted(self._agents.values(), key=lambda item: item.agent_id)

    def active_leases(self, agent_id: str) -> int:
        with self._lock:
            if agent_id not in self._agents:
                raise KeyError(agent_id)
            return self._active[agent_id]
