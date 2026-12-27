"""Directed graph workflow with bounded loops, guards, and explicit termination."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Any


@dataclass(frozen=True)
class Node:
    name: str
    action: Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    condition: Callable[[dict[str, Any]], bool] = lambda _state: True


class GraphWorkflow:
    def __init__(self, nodes: list[Node], edges: list[Edge], *, max_steps: int = 30) -> None:
        if not nodes:
            raise ValueError("workflow requires at least one node")
        if max_steps < 1:
            raise ValueError("max_steps must be positive")
        self.nodes = {node.name: node for node in nodes}
        self.edges = tuple(edges)
        self.max_steps = max_steps
        if len(self.nodes) != len(nodes):
            raise ValueError("node names must be unique")
        if any(not node.name.strip() for node in nodes):
            raise ValueError("node names must be non-empty")
        for edge in edges:
            if edge.source not in self.nodes or edge.target not in self.nodes:
                raise ValueError(f"edge references unknown node: {edge}")

    def run(
        self,
        start: str,
        state: dict[str, Any] | None = None,
        *,
        stop: Callable[[dict[str, Any]], bool] = lambda _state: False,
    ) -> dict[str, Any]:
        if start not in self.nodes:
            raise KeyError(start)
        data = dict(state or {})
        trace: list[str] = []
        current = start
        for step in range(1, self.max_steps + 1):
            trace.append(current)
            try:
                next_data = self.nodes[current].action(data)
                if not isinstance(next_data, dict):
                    raise TypeError(f"node {current!r} must return a dictionary state")
                data = next_data
                if stop(data):
                    return {"state": data, "trace": trace, "terminated": True, "reason": "stop condition", "steps": step}
                eligible = [edge for edge in self.edges if edge.source == current and edge.condition(data)]
            except Exception as exc:
                return {
                    "state": data, "trace": trace, "terminated": False,
                    "reason": f"node or guard error: {type(exc).__name__}: {exc}", "steps": step,
                }
            if not eligible:
                return {"state": data, "trace": trace, "terminated": True, "reason": "no eligible outgoing edge", "steps": step}
            current = eligible[0].target
        return {
            "state": data, "trace": trace, "terminated": False,
            "reason": f"max_steps={self.max_steps} reached", "steps": self.max_steps,
        }
