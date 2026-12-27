"""Provider resilience, bounded usage accounting, and ordered fallbacks.

Token estimation is intentionally labelled approximate. Strict production cost
controls must use provider/model tokenizers and billing/usage reconciliation.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import threading
import time
from typing import Sequence

from ..runtime import BudgetExceeded, Completion, Message, ModelError, ModelProvider, estimate_tokens


class ProviderUnavailable(ModelError):
    """A provider is not available (for example, an open circuit breaker)."""


@dataclass
class CircuitState:
    failures: int = 0
    opened_at: float | None = None
    half_open_probe: bool = False


class CircuitBreakerProvider:
    """Serialize one half-open probe and block calls while the circuit is open."""

    def __init__(self, provider: ModelProvider, *, failure_threshold: int = 3,
                 reset_after_seconds: float = 15.0, clock=time.monotonic) -> None:
        if isinstance(failure_threshold, bool) or not isinstance(failure_threshold, int) or failure_threshold < 1:
            raise ValueError("failure_threshold must be a positive integer")
        if (isinstance(reset_after_seconds, bool) or not isinstance(reset_after_seconds, (int, float))
                or not math.isfinite(reset_after_seconds) or reset_after_seconds <= 0):
            raise ValueError("reset_after_seconds must be finite and positive")
        if not callable(getattr(provider, "complete", None)) or not isinstance(getattr(provider, "name", None), str):
            raise TypeError("provider must expose name and complete()")
        self.provider, self.failure_threshold = provider, failure_threshold
        self.reset_after_seconds, self.clock = float(reset_after_seconds), clock
        self.state = CircuitState()
        self._lock = threading.Lock()

    @property
    def name(self) -> str:
        return f"circuit({self.provider.name})"

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 256) -> Completion:
        with self._lock:
            now = self.clock()
            if self.state.opened_at is not None:
                if now - self.state.opened_at < self.reset_after_seconds:
                    raise ProviderUnavailable("provider circuit is open")
                if self.state.half_open_probe:
                    raise ProviderUnavailable("provider circuit is awaiting a half-open probe")
                self.state.half_open_probe = True
        try:
            completion = self.provider.complete(messages, max_tokens=max_tokens)
        except Exception:
            with self._lock:
                self.state.failures += 1
                self.state.half_open_probe = False
                if self.state.failures >= self.failure_threshold:
                    self.state.opened_at = self.clock()
            raise
        with self._lock:
            self.state.failures = 0
            self.state.opened_at = None
            self.state.half_open_probe = False
        return completion


class BudgetedProvider:
    """Thread-safe serialized budget wrapper with preflight and actual usage ledger.

    The call is serialized so two concurrent requests cannot both pass the same
    remaining-budget check. This is intentionally conservative. The input-token
    estimate is still heuristic and is not a provider billing guarantee.
    """

    def __init__(self, provider: ModelProvider, *, token_budget: int,
                 cost_budget_usd: float | None = None,
                 input_cost_per_million: float = 0.0, output_cost_per_million: float = 0.0) -> None:
        if isinstance(token_budget, bool) or not isinstance(token_budget, int) or token_budget < 1:
            raise ValueError("token_budget must be a positive integer")
        rates = (input_cost_per_million, output_cost_per_million)
        if any(isinstance(rate, bool) or not isinstance(rate, (int, float)) or not math.isfinite(rate) or rate < 0 for rate in rates):
            raise ValueError("provider cost rates must be finite and non-negative")
        if cost_budget_usd is not None and (
            isinstance(cost_budget_usd, bool) or not isinstance(cost_budget_usd, (int, float))
            or not math.isfinite(cost_budget_usd) or cost_budget_usd < 0
        ):
            raise ValueError("cost budget must be finite and non-negative")
        if not callable(getattr(provider, "complete", None)) or not isinstance(getattr(provider, "name", None), str):
            raise TypeError("provider must expose name and complete()")
        self.provider = provider
        self.token_budget = token_budget
        self.cost_budget_usd = float(cost_budget_usd) if cost_budget_usd is not None else None
        self.input_rate = float(input_cost_per_million)
        self.output_rate = float(output_cost_per_million)
        self.input_tokens = self.output_tokens = 0
        self.spent_usd = 0.0
        self._lock = threading.Lock()

    @property
    def name(self) -> str:
        return f"budgeted({self.provider.name})"

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 256) -> Completion:
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens < 1:
            raise ValueError("max_tokens must be a positive integer")
        if not messages:
            raise ModelError("At least one message is required")
        estimated_input = sum(estimate_tokens(item.content) for item in messages)
        estimated_total = estimated_input + max_tokens
        with self._lock:
            if self.input_tokens + self.output_tokens + estimated_total > self.token_budget:
                raise BudgetExceeded("provider token budget would be exceeded")
            estimated_cost = (
                estimated_input * self.input_rate + max_tokens * self.output_rate
            ) / 1_000_000
            if self.cost_budget_usd is not None and self.spent_usd + estimated_cost > self.cost_budget_usd:
                raise BudgetExceeded("provider cost budget would be exceeded")
            completion = self.provider.complete(messages, max_tokens=max_tokens)
            if not isinstance(completion, Completion):
                raise ModelError("provider returned an invalid Completion object")
            actual_cost = (
                completion.input_tokens * self.input_rate + completion.output_tokens * self.output_rate
            ) / 1_000_000
            self.input_tokens += completion.input_tokens
            self.output_tokens += completion.output_tokens
            self.spent_usd += actual_cost
            # Record real returned usage even if it violates the configured budget.
            # This cannot undo provider spend, but it prevents subsequent calls.
            if self.input_tokens + self.output_tokens > self.token_budget:
                raise BudgetExceeded("provider returned usage above token budget; usage was recorded")
            if self.cost_budget_usd is not None and self.spent_usd > self.cost_budget_usd:
                raise BudgetExceeded("provider returned usage above cost budget; spend was recorded")
            if completion.output_tokens > max_tokens:
                raise ModelError("provider output usage exceeded max_tokens contract")
            return completion

    def usage(self) -> dict[str, int | float]:
        with self._lock:
            return {
                "input_tokens": self.input_tokens, "output_tokens": self.output_tokens,
                "total_tokens": self.input_tokens + self.output_tokens, "spent_usd": self.spent_usd,
                "remaining_tokens": max(0, self.token_budget - self.input_tokens - self.output_tokens),
            }


class FallbackProvider:
    """Try providers in order; keep a compact attempt trace for observability."""

    def __init__(self, providers: Sequence[ModelProvider], *,
                 fallback_on: tuple[type[Exception], ...] = (ModelError,)) -> None:
        if not providers:
            raise ValueError("at least one provider is required")
        if any(not callable(getattr(item, "complete", None)) or not isinstance(getattr(item, "name", None), str)
               for item in providers):
            raise TypeError("each provider must expose name and complete()")
        if not isinstance(fallback_on, tuple) or not fallback_on or any(
            not isinstance(item, type) or not issubclass(item, Exception) for item in fallback_on
        ):
            raise ValueError("fallback_on must be a tuple of Exception classes")
        self.providers = tuple(providers)
        self.fallback_on = fallback_on
        self.last_trace: list[dict[str, str]] = []
        self._lock = threading.Lock()

    @property
    def name(self) -> str:
        return "fallback[" + ",".join(provider.name for provider in self.providers) + "]"

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 256) -> Completion:
        trace = []
        last_error: Exception | None = None
        for provider in self.providers:
            try:
                result = provider.complete(messages, max_tokens=max_tokens)
                trace.append({"provider": provider.name, "decision": "success"})
                with self._lock:
                    self.last_trace = trace
                return result
            except self.fallback_on as exc:
                last_error = exc
                trace.append({"provider": provider.name, "decision": "fallback", "error": type(exc).__name__})
        with self._lock:
            self.last_trace = trace
        raise ProviderUnavailable(
            "all configured providers failed: " + "; ".join(
                f"{row['provider']}={row.get('error', 'failed')}" for row in trace
            )
        ) from last_error
