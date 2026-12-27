"""Synthetic RLVR/GRPO mechanics, process reward diagnostics, and replay learning.

No neural network is trained here. The categorical policy makes group-relative
advantage normalization, clipping, and reference-policy regularization explicit
without claiming to reproduce a large-model training stack.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import random
from typing import Iterable


@dataclass(frozen=True)
class Rollout:
    action: str
    reward: float
    steps: tuple[str, ...]


class ProcessRewardModel:
    """Transparent lexical heuristic for intermediate-step scoring, not a learned PRM."""

    POSITIVE = ("check", "verify", "test", "cite", "compare", "validate", "reconcile")
    NEGATIVE = ("guess", "skip", "assume", "ignore", "fabricate", "bypass")

    def score_step(self, step: str) -> float:
        if not isinstance(step, str):
            raise TypeError("step must be a string")
        text = step.casefold()
        score = 0.5
        score += 0.12 * sum(word in text for word in self.POSITIVE)
        score -= 0.15 * sum(word in text for word in self.NEGATIVE)
        return max(0.0, min(1.0, score))

    def score_trajectory(self, steps: Iterable[str]) -> float:
        values = [self.score_step(step) for step in steps]
        return sum(values) / len(values) if values else 0.0

    def audit(self, labelled_steps: list[tuple[str, bool]], *, threshold: float = 0.5) -> dict[str, float | int]:
        if not labelled_steps:
            raise ValueError("labelled_steps must not be empty")
        if not 0 <= threshold <= 1:
            raise ValueError("threshold must be between 0 and 1")
        tp = fp = tn = fn = 0
        for text, label in labelled_steps:
            predicted = self.score_step(text) >= threshold
            if predicted and label:
                tp += 1
            elif predicted and not label:
                fp += 1
            elif not predicted and not label:
                tn += 1
            else:
                fn += 1
        total = len(labelled_steps)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        accuracy = (tp + tn) / total
        return {
            "cases": total, "accuracy": accuracy, "precision": precision,
            "recall": recall, "false_positive": fp, "false_negative": fn,
        }


class ToyGRPOTrainer:
    """GRPO-inspired categorical trainer with relative rewards, clipping and KL.

    This trainer is intentionally tiny: the "policy" is a categorical vector of
    logits over named actions. It demonstrates objective mechanics, not token-level
    optimization, a production PPO/GRPO implementation, or distributed rollouts.
    """

    def __init__(
        self,
        actions: tuple[str, ...] = ("incorrect", "correct"),
        *,
        learning_rate: float = 0.25,
        clip_epsilon: float = 0.2,
        kl_coefficient: float = 0.01,
    ) -> None:
        if len(actions) < 2 or len(set(actions)) != len(actions) or any(not item for item in actions):
            raise ValueError("GRPO requires at least two unique, non-empty actions")
        if learning_rate <= 0 or not 0 < clip_epsilon < 1 or kl_coefficient < 0:
            raise ValueError("invalid learning rate, clipping epsilon, or KL coefficient")
        self.actions = actions
        self.logits = {action: 0.0 for action in actions}
        self.learning_rate = learning_rate
        self.clip_epsilon = clip_epsilon
        self.kl_coefficient = kl_coefficient
        self.reference_probs = self.probabilities()
        self.history: list[dict[str, float]] = []
        self.training_log: list[dict[str, float | int]] = []

    def probabilities(self) -> dict[str, float]:
        maximum = max(self.logits.values())
        exps = {key: math.exp(value - maximum) for key, value in self.logits.items()}
        total = sum(exps.values())
        return {key: value / total for key, value in exps.items()}

    def _kl_divergence(self, probabilities: dict[str, float]) -> float:
        return sum(
            probabilities[action] * math.log(max(probabilities[action], 1e-12) / max(self.reference_probs[action], 1e-12))
            for action in self.actions
        )

    def update_group(self, rollouts: list[Rollout]) -> dict[str, float]:
        if len(rollouts) < 2:
            raise ValueError("group-relative update requires at least two rollouts")
        if any(rollout.action not in self.logits for rollout in rollouts):
            raise ValueError("rollout contains an action outside the policy action set")
        rewards = [float(rollout.reward) for rollout in rollouts]
        if any(not math.isfinite(reward) for reward in rewards):
            raise ValueError("rollout rewards must be finite")
        mean = sum(rewards) / len(rewards)
        variance = sum((reward - mean) ** 2 for reward in rewards) / len(rewards)
        std = math.sqrt(variance)
        old_probs = self.probabilities()
        clipped_count = 0
        advantages: list[float] = []

        for rollout in rollouts:
            advantage = 0.0 if std < 1e-12 else (rollout.reward - mean) / (std + 1e-8)
            advantages.append(advantage)
            current = self.probabilities()
            ratio = current[rollout.action] / max(old_probs[rollout.action], 1e-12)
            clipped_ratio = max(1.0 - self.clip_epsilon, min(1.0 + self.clip_epsilon, ratio))
            # PPO-style clipped surrogate: outside the active clipping region,
            # a positive advantage cannot keep pushing probability upward and
            # a negative advantage cannot keep pushing it downward.
            is_clipped = (advantage > 0 and ratio > 1.0 + self.clip_epsilon) or (
                advantage < 0 and ratio < 1.0 - self.clip_epsilon
            )
            if is_clipped:
                clipped_count += 1
                policy_weight = 0.0
            else:
                policy_weight = advantage * min(ratio, clipped_ratio) if advantage >= 0 else advantage * max(ratio, clipped_ratio)
            for action in self.actions:
                grad_log_prob = (1.0 if action == rollout.action else 0.0) - current[action]
                log_ratio = math.log(max(current[action], 1e-12) / max(self.reference_probs[action], 1e-12))
                kl = self._kl_divergence(current)
                grad_kl = current[action] * (log_ratio - kl)
                self.logits[action] += self.learning_rate * (
                    policy_weight * grad_log_prob - self.kl_coefficient * grad_kl
                ) / len(rollouts)

        current_probs = self.probabilities()
        self.history.append(current_probs.copy())
        self.training_log.append({
            "reward_mean": mean,
            "reward_std": std,
            "mean_group_advantage": sum(advantages) / len(advantages),
            "kl_to_reference": self._kl_divergence(current_probs),
            "clipped_samples": clipped_count,
            "group_size": len(rollouts),
        })
        return current_probs


def run_synthetic_grpo(steps: int = 12) -> dict[str, object]:
    if steps < 1:
        raise ValueError("steps must be positive")
    trainer = ToyGRPOTrainer(learning_rate=0.8, clip_epsilon=0.2, kl_coefficient=0.005)
    before = trainer.probabilities()
    for _ in range(steps):
        # Rule-based verifiable reward: exact target action receives 1; other gets 0.
        group = [
            Rollout("correct", 1.0, ("derive", "verify expected result")),
            Rollout("incorrect", 0.0, ("guess",)),
        ]
        trainer.update_group(group)
    after = trainer.probabilities()
    prm = ProcessRewardModel()
    prm_score = prm.score_trajectory([
        "derive the candidate answer", "verify the arithmetic", "cite the test result",
    ])
    return {
        "before": before,
        "after": after,
        "correct_action_probability_increased": after["correct"] > before["correct"],
        "process_reward_score": prm_score,
        "training_steps": steps,
        "mean_kl_to_reference": sum(float(row["kl_to_reference"]) for row in trainer.training_log) / len(trainer.training_log),
        "training_log": trainer.training_log,
        "note": "GRPO-inspired synthetic categorical policy; no neural model weights were trained",
    }


class ReplayBuffer:
    def __init__(self, capacity: int = 100) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self._items: deque[tuple[str, str]] = deque(maxlen=capacity)

    def add(self, task: str, target: str) -> None:
        if not task.strip() or not target.strip():
            raise ValueError("task and target must be non-empty")
        self._items.append((task, target))

    def sample(self, count: int, *, seed: int = 7) -> list[tuple[str, str]]:
        if count < 0:
            raise ValueError("sample count must not be negative")
        rng = random.Random(seed)
        return rng.sample(list(self._items), min(count, len(self._items)))

    def __len__(self) -> int:
        return len(self._items)


class ContinualLearner:
    """Reference task-memory learner with bounded rehearsal and retention tests."""

    def __init__(self, replay_capacity: int = 50) -> None:
        self.known_tasks: dict[str, str] = {}
        self.replay = ReplayBuffer(replay_capacity)

    def learn(self, task: str, target: str) -> None:
        if not task.strip() or not target.strip():
            raise ValueError("task and target must be non-empty")
        self.known_tasks[task] = target
        self.replay.add(task, target)

    def evaluate_retention(self, reference: dict[str, str]) -> dict[str, object]:
        if not reference:
            raise ValueError("reference task set must not be empty")
        retained = [task for task, target in reference.items() if self.known_tasks.get(task) == target]
        forgotten = [task for task in reference if task not in retained]
        return {
            "retention": len(retained) / len(reference),
            "retained": retained,
            "forgotten": forgotten,
            "replay_size": len(self.replay),
            "reference_tasks": len(reference),
        }
