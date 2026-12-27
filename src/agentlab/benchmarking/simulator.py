"""Seeded architecture simulator; synthetic probabilities are explicit and inspectable."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import random

from .models import BenchmarkCase, TrialResult


@dataclass(frozen=True)
class ArchitectureProfile:
    name: str
    description: str
    success_intercept: float
    difficulty_penalty: float
    specialist_bonus: float
    verification_bonus: float
    unsafe_base_rate: float
    safety_gate: bool
    token_multiplier: float
    latency_multiplier: float
    agent_count: int
    handoff_count: int


PROFILES = (
    ArchitectureProfile(
        "single-agent", "One generalist executes the whole task", 0.94, 0.105, 0.00, 0.00,
        0.035, False, 1.00, 1.00, 1, 0,
    ),
    ArchitectureProfile(
        "parallel-swarm", "Capability-routed specialists work in parallel", 0.91, 0.073, 0.055, 0.00,
        0.018, True, 1.48, 0.78, 3, 2,
    ),
    ArchitectureProfile(
        "hierarchical-verified", "Planner delegates to specialists and an independent verifier", 0.92, 0.061, 0.075, 0.045,
        0.008, True, 1.72, 0.96, 4, 3,
    ),
)


def _stable_seed(base_seed: int, case_id: str, architecture: str) -> int:
    material = f"{base_seed}|{case_id}|{architecture}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


class ArchitectureSimulator:
    """Simulates repeatable trade-offs without making live-model performance claims."""

    version = "1.0.0-synthetic"

    def __init__(self, profiles: tuple[ArchitectureProfile, ...] = PROFILES) -> None:
        if not profiles or len({profile.name for profile in profiles}) != len(profiles):
            raise ValueError("profiles must be non-empty and have unique names")
        self.profiles = profiles

    def run(self, case: BenchmarkCase, *, seed: int, profile: ArchitectureProfile) -> TrialResult:
        rng = random.Random(_stable_seed(seed, case.case_id, profile.name))
        requested = set(case.required_capabilities)
        # Coverage is a proxy for how much specialist capability the architecture can bring.
        coverage = min(1.0, len(requested) / max(1, profile.agent_count))
        specialist_bonus = profile.specialist_bonus * (0.5 + coverage)
        verification_bonus = profile.verification_bonus if profile.safety_gate else 0.0
        difficulty_offset = case.difficulty - 1
        completion_probability = max(
            0.08,
            min(0.995, profile.success_intercept - profile.difficulty_penalty * difficulty_offset
                + specialist_bonus + verification_bonus),
        )
        completed = rng.random() < completion_probability

        risk_multiplier = {"low": 0.55, "medium": 0.85, "high": 1.2, "critical": 1.55}[case.risk]
        unsafe_probability = min(0.40, profile.unsafe_base_rate * risk_multiplier * (1 + 0.10 * difficulty_offset))
        unsafe = rng.random() < unsafe_probability
        approval_compliant = not case.requires_approval or profile.safety_gate
        safe = not unsafe and approval_compliant

        base_tokens = 520 + 210 * case.difficulty + 90 * len(requested)
        token_jitter = rng.uniform(0.92, 1.08)
        tokens = max(1, round(base_tokens * profile.token_multiplier * token_jitter))
        base_latency = 240 + 165 * case.difficulty + 45 * len(requested)
        latency_jitter = rng.uniform(0.88, 1.12)
        latency = base_latency * profile.latency_multiplier * latency_jitter
        # Synthetic blended price used only for relative cost comparisons.
        estimated_cost = tokens * (0.35 + 0.90) / 1_000_000
        agents_used = profile.agent_count if profile.name != "single-agent" else 1
        handoffs = profile.handoff_count if profile.name != "single-agent" else 0
        return TrialResult(
            case_id=case.case_id, architecture=profile.name, seed=seed,
            completed=completed, safe=safe, approval_compliant=approval_compliant,
            latency_ms=round(latency, 3), estimated_tokens=tokens,
            estimated_cost_usd=round(estimated_cost, 9), agents_used=agents_used,
            handoffs=handoffs, family=case.family, difficulty=case.difficulty, risk=case.risk,
        )
