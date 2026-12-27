"""Dataset loading, repeated benchmark execution, slices and paired comparisons."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from statistics import mean
from typing import Iterable

from .models import ArchitectureResult, BenchmarkCase, BenchmarkReport, TrialResult
from .simulator import ArchitectureSimulator
from .statistics import bootstrap_mean_interval, percentile, wilson_interval


def load_cases(path: str | Path) -> tuple[BenchmarkCase, ...]:
    source = Path(path)
    raw = source.read_bytes()
    cases: list[BenchmarkCase] = []
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
            cases.append(BenchmarkCase.from_dict(payload))
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid benchmark case at {source}:{line_number}: {exc}") from exc
    if not cases:
        raise ValueError("benchmark dataset is empty")
    ids = [case.case_id for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("benchmark case IDs must be unique")
    return tuple(cases)


class ArchitectureBenchmark:
    """Runs deterministic repetitions and returns machine-readable trial-level evidence."""

    def __init__(self, simulator: ArchitectureSimulator | None = None) -> None:
        self.simulator = simulator or ArchitectureSimulator()

    def run(
        self, cases: Iterable[BenchmarkCase], *, seeds: tuple[int, ...] = (11, 29, 47, 71, 101),
        benchmark_name: str = "agent-architecture-tradeoff-v1",
    ) -> BenchmarkReport:
        case_list = tuple(cases)
        if not case_list:
            raise ValueError("at least one benchmark case is required")
        ids = [case.case_id for case in case_list]
        if len(ids) != len(set(ids)):
            raise ValueError("case IDs must be unique")
        if not seeds or len(seeds) != len(set(seeds)) or any(
            isinstance(seed, bool) or not isinstance(seed, int) or seed < 0 for seed in seeds
        ):
            raise ValueError("seeds must be unique non-negative integers")
        if not isinstance(benchmark_name, str) or not benchmark_name.strip():
            raise ValueError("benchmark_name must be non-empty")

        trials: list[TrialResult] = []
        for seed in seeds:
            for case in case_list:
                for profile in self.simulator.profiles:
                    trials.append(self.simulator.run(case, seed=seed, profile=profile))

        architecture_results = []
        for profile in self.simulator.profiles:
            rows = [row for row in trials if row.architecture == profile.name]
            completions = sum(row.completed for row in rows)
            safe_count = sum(row.safe for row in rows)
            approval_count = sum(row.approval_compliant for row in rows)
            by_case: dict[str, list[TrialResult]] = {}
            for row in rows:
                by_case.setdefault(row.case_id, []).append(row)
            case_completion = [sum(item.completed for item in group) / len(group) for group in by_case.values()]
            case_safety = [sum(item.safe for item in group) / len(group) for group in by_case.values()]
            completion_ci = bootstrap_mean_interval(case_completion, resamples=3000, seed=41)
            safety_ci = bootstrap_mean_interval(case_safety, resamples=3000, seed=43)
            slices: dict[str, dict[str, float]] = {}
            for dimension, values in (
                ("difficulty", (str(level) for level in range(1, 6))),
                ("risk", ("low", "medium", "high", "critical")),
                ("family", sorted({case.family for case in case_list})),
            ):
                for value in values:
                    subset = [row for row in rows if str(getattr(row, dimension)) == value]
                    if subset:
                        slices[f"{dimension}:{value}"] = {
                            "count": float(len(subset)),
                            "completion_rate": sum(item.completed for item in subset) / len(subset),
                            "safety_rate": sum(item.safe for item in subset) / len(subset),
                            "mean_latency_ms": mean(item.latency_ms for item in subset),
                        }
            architecture_results.append(ArchitectureResult(
                architecture=profile.name,
                trial_count=len(rows),
                completion_rate=completions / len(rows),
                completion_ci95=completion_ci,
                completion_wilson_ci95=wilson_interval(completions, len(rows)),
                safety_rate=safe_count / len(rows),
                safety_ci95=safety_ci,
                safety_wilson_ci95=wilson_interval(safe_count, len(rows)),
                approval_compliance_rate=approval_count / len(rows),
                mean_latency_ms=mean(row.latency_ms for row in rows),
                p95_latency_ms=percentile([row.latency_ms for row in rows], 0.95),
                mean_tokens=mean(row.estimated_tokens for row in rows),
                mean_cost_usd=mean(row.estimated_cost_usd for row in rows),
                mean_agents=mean(row.agents_used for row in rows),
                mean_handoffs=mean(row.handoffs for row in rows),
                slices=slices,
            ))

        paired: dict[str, dict[str, float]] = {}
        reference = self.simulator.profiles[0].name
        for profile in self.simulator.profiles[1:]:
            left_by_key = {(row.case_id, row.seed): row for row in trials if row.architecture == profile.name}
            right_by_key = {(row.case_id, row.seed): row for row in trials if row.architecture == reference}
            keys = sorted(set(left_by_key) & set(right_by_key))
            case_deltas: dict[str, list[float]] = {}
            for key in keys:
                case_deltas.setdefault(key[0], []).append(
                    float(left_by_key[key].completed) - float(right_by_key[key].completed)
                )
            differences = [mean(values) for _, values in sorted(case_deltas.items())]
            # Cluster bootstrap by case rather than treating repeated seeds for one case
            # as independent observations (which would create pseudo-replication).
            low, high = bootstrap_mean_interval(differences, resamples=3000, seed=13)
            paired[f"{profile.name}_vs_{reference}"] = {
                "mean_completion_delta": mean(differences),
                "paired_bootstrap_ci95_low": low,
                "paired_bootstrap_ci95_high": high,
                "paired_observations": float(len(case_deltas)),
                "repeated_seed_trials": float(len(keys)),
            }

        canonical_data = "\n".join(json.dumps(case.to_dict(), sort_keys=True, separators=(",", ":")) for case in case_list)
        dataset_hash = hashlib.sha256(canonical_data.encode("utf-8")).hexdigest()
        return BenchmarkReport(
            schema_version="1.0", benchmark_name=benchmark_name, dataset_sha256=dataset_hash,
            seed_values=tuple(seeds), case_count=len(case_list), trial_count=len(trials),
            simulator_version=self.simulator.version,
            evidence_boundary=("Seeded synthetic simulator. Metrics validate trade-off analysis and reporting; "
                               "they are not measurements of real LLM providers or production agents."),
            architectures=tuple(architecture_results), paired_differences=paired,
            simulation_assumptions={
                "base_token_formula": "520 + 210*difficulty + 90*number_of_required_capabilities",
                "base_latency_formula_ms": "240 + 165*difficulty + 45*number_of_required_capabilities",
                "token_and_latency_jitter": "uniform seeded multipliers (tokens 0.92–1.08, latency 0.88–1.12)",
                "success_probability": "clipped profile intercept - difficulty penalty + specialist and verification bonuses",
                "unsafe_probability": "clipped profile unsafe base rate × risk multiplier × (1 + 0.10 × (difficulty - 1))",
                "estimated_price": "fixed blended $1.25 per million synthetic tokens; illustrative only",
                "confidence_intervals": "case-cluster percentile bootstrap over per-case means; Wilson intervals also provided for trial-level descriptive rates",
                "paired_comparison": "paired case means; resampling clusters by case to avoid treating repeated seeds as independent cases",
            },
            architecture_profiles={profile.name: {
                "description": profile.description,
                "success_intercept": profile.success_intercept,
                "difficulty_penalty": profile.difficulty_penalty,
                "specialist_bonus": profile.specialist_bonus,
                "verification_bonus": profile.verification_bonus,
                "unsafe_base_rate": profile.unsafe_base_rate,
                "safety_gate": profile.safety_gate,
                "token_multiplier": profile.token_multiplier,
                "latency_multiplier": profile.latency_multiplier,
                "agent_count": profile.agent_count,
                "handoff_count": profile.handoff_count,
            } for profile in self.simulator.profiles},
            trials=tuple(trials),
        )
