"""Capability-, latency-, context-, and cost-aware model routing."""
from __future__ import annotations

from dataclasses import dataclass
import math
from .runtime import BudgetExceeded, ModelProvider, Message, Completion, estimate_tokens


@dataclass(frozen=True)
class ModelProfile:
    name: str
    provider: ModelProvider
    capabilities: frozenset[str]
    input_cost_per_million: float
    output_cost_per_million: float
    expected_latency_ms: int
    context_tokens: int


@dataclass(frozen=True)
class RouteDecision:
    selected_model: str
    reason: str
    estimated_input_tokens: int
    max_output_tokens: int
    estimated_cost_usd: float
    required_capabilities: tuple[str, ...]


class ModelRouter:
    def __init__(self, profiles: list[ModelProfile], *, max_cost_usd: float = 0.01) -> None:
        if not isinstance(profiles, list) or not profiles:
            raise ValueError("At least one model profile is required")
        if not isinstance(max_cost_usd, (int, float)) or isinstance(max_cost_usd, bool) or not math.isfinite(max_cost_usd) or max_cost_usd < 0:
            raise ValueError("max_cost_usd must be a finite non-negative number")
        names: list[str] = []
        for profile in profiles:
            if not isinstance(profile, ModelProfile):
                raise TypeError("profiles must contain ModelProfile values")
            if not isinstance(profile.name, str) or not profile.name.strip():
                raise ValueError("model profile names must be non-empty strings")
            names.append(profile.name)
            if not callable(getattr(profile.provider, "complete", None)):
                raise TypeError(f"profile {profile.name}: provider must expose callable complete()")
            if not isinstance(profile.capabilities, (set, frozenset)) or any(
                not isinstance(capability, str) or not capability.strip()
                for capability in profile.capabilities
            ):
                raise ValueError(f"profile {profile.name}: capabilities must be non-empty strings")
            for label, value in (
                ("input_cost_per_million", profile.input_cost_per_million),
                ("output_cost_per_million", profile.output_cost_per_million),
            ):
                if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
                    raise ValueError(f"profile {profile.name}: {label} must be finite and non-negative")
            if (
                not isinstance(profile.context_tokens, int)
                or isinstance(profile.context_tokens, bool)
                or profile.context_tokens < 1
                or not isinstance(profile.expected_latency_ms, int)
                or isinstance(profile.expected_latency_ms, bool)
                or profile.expected_latency_ms < 0
            ):
                raise ValueError(f"profile {profile.name}: invalid context or latency limit")
        if len(names) != len(set(names)):
            raise ValueError("model profile names must be unique")
        self.profiles = tuple(profiles)
        self.max_cost_usd = float(max_cost_usd)

    def choose(
        self,
        task: str,
        messages: list[Message],
        *,
        max_output_tokens: int = 256,
        required_capabilities: set[str] | None = None,
    ) -> tuple[ModelProfile, RouteDecision]:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task must be a non-empty string")
        if not isinstance(messages, list) or not messages or any(not isinstance(message, Message) for message in messages):
            raise ValueError("messages must be a non-empty list of Message values")
        if not isinstance(max_output_tokens, int) or isinstance(max_output_tokens, bool) or max_output_tokens < 1:
            raise ValueError("max_output_tokens must be a positive integer")
        if required_capabilities is not None:
            if not isinstance(required_capabilities, (set, frozenset)) or any(
                not isinstance(item, str) or not item.strip() for item in required_capabilities
            ):
                raise ValueError("required_capabilities must be a set of non-empty strings")
        required = set(required_capabilities) if required_capabilities is not None else (
            {"reasoning"} if any(key in task.casefold() for key in ("prove", "verify", "complex", "plan")) else {"general"}
        )
        if not required:
            required = {"general"}
        input_tokens = sum(estimate_tokens(message.content) for message in messages)
        candidates = [profile for profile in self.profiles if required.issubset(profile.capabilities)]
        candidates = [profile for profile in candidates if input_tokens + max_output_tokens <= profile.context_tokens]
        if not candidates:
            raise BudgetExceeded("No model supports the requested capability and context budget")

        def estimated_cost(profile: ModelProfile) -> float:
            return (input_tokens * profile.input_cost_per_million + max_output_tokens * profile.output_cost_per_million) / 1_000_000

        affordable = [profile for profile in candidates if estimated_cost(profile) <= self.max_cost_usd]
        if not affordable:
            raise BudgetExceeded("All compatible model routes exceed the configured cost ceiling")
        chosen = min(affordable, key=lambda profile: (estimated_cost(profile), profile.expected_latency_ms, profile.name))
        cost = estimated_cost(chosen)
        return chosen, RouteDecision(
            selected_model=chosen.name,
            reason=f"capability={','.join(sorted(required))}; cost<={self.max_cost_usd:.6f} USD; latency tie-break",
            estimated_input_tokens=input_tokens,
            max_output_tokens=max_output_tokens,
            estimated_cost_usd=cost,
            required_capabilities=tuple(sorted(required)),
        )

    def complete(
        self,
        task: str,
        messages: list[Message],
        *,
        max_output_tokens: int = 256,
        required_capabilities: set[str] | None = None,
    ) -> tuple[Completion, RouteDecision]:
        profile, decision = self.choose(
            task, messages, max_output_tokens=max_output_tokens,
            required_capabilities=required_capabilities,
        )
        completion = profile.provider.complete(messages, max_tokens=max_output_tokens)
        if not isinstance(completion, Completion):
            raise TypeError(f"provider {profile.name} returned a non-Completion value")
        return completion, decision
