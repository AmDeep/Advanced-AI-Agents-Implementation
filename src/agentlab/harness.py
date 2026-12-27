"""Central agent harness for model calls, budgets, and redacted telemetry."""
from __future__ import annotations

from dataclasses import dataclass, field
from .observability import json_safe
from .runtime import ModelProvider, Message, Completion, estimate_tokens, BudgetExceeded


@dataclass
class HarnessTrace:
    events: list[dict[str, object]] = field(default_factory=list)

    def record(self, event: str, **details: object) -> None:
        self.events.append(json_safe({"event": event, **details}))


class AgentHarness:
    def __init__(self, provider: ModelProvider, *, token_budget: int = 2_000) -> None:
        if token_budget < 1:
            raise ValueError("token_budget must be positive")
        self.provider = provider
        self.token_budget = token_budget
        self.spent_tokens = 0
        self.trace = HarnessTrace()

    @property
    def remaining_tokens(self) -> int:
        return max(0, self.token_budget - self.spent_tokens)

    def reset(self) -> None:
        self.spent_tokens = 0
        self.trace = HarnessTrace()

    def run(self, system: str, user: str, *, max_output_tokens: int = 256) -> Completion:
        if not isinstance(system, str) or not isinstance(user, str):
            raise TypeError("system and user prompts must be strings")
        if max_output_tokens < 1:
            raise ValueError("max_output_tokens must be positive")
        messages = [Message("system", system), Message("user", user)]
        estimate = sum(estimate_tokens(message.content) for message in messages) + max_output_tokens
        if self.spent_tokens + estimate > self.token_budget:
            self.trace.record("budget_rejected", estimated=estimate, remaining=self.remaining_tokens)
            raise BudgetExceeded("request rejected before provider call: token budget would be exceeded")
        self.trace.record(
            "model_request", provider=getattr(self.provider, "name", "custom"),
            estimated_tokens=estimate, remaining_before=self.remaining_tokens,
        )
        result = self.provider.complete(messages, max_tokens=max_output_tokens)
        actual = result.input_tokens + result.output_tokens
        self.spent_tokens += actual
        self.trace.record(
            "model_response", model=result.model, input_tokens=result.input_tokens,
            output_tokens=result.output_tokens, actual_tokens=actual,
            remaining_after=self.remaining_tokens,
        )
        if self.spent_tokens > self.token_budget:
            self.trace.record("provider_usage_overrun", over_by=self.spent_tokens - self.token_budget)
            raise BudgetExceeded("provider-reported usage exceeded the configured token budget")
        return result
