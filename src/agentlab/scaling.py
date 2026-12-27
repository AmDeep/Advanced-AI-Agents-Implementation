"""Budgeted test-time compute strategies with explicit verifier accounting.

The implementations are intentionally small, deterministic baselines. They
provide comparable budget contracts for best-of-N, self-consistency, adaptive
sampling and bounded beam/tree search; they are not paper-faithful replicas of
Tree of Thoughts, MCTS, LATS, or provider-specific reasoning controls.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
from typing import Callable, Iterable


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    answer: str
    verifier_score: float
    generation_cost: int


@dataclass(frozen=True)
class ScalingResult:
    selected: Candidate
    candidates: tuple[Candidate, ...]
    total_cost: int
    budget: int
    unspent_budget: int


@dataclass(frozen=True)
class ConsensusResult:
    selected: Candidate
    candidates: tuple[Candidate, ...]
    normalized_answer: str
    vote_count: int
    agreement_rate: float
    total_cost: int
    budget: int
    unspent_budget: int


@dataclass(frozen=True)
class AdaptiveScalingResult:
    result: ScalingResult
    stopped_early: bool
    stop_reason: str


@dataclass(frozen=True)
class SearchNode:
    node_id: str
    parent_id: str | None
    depth: int
    state: str
    verifier_score: float
    generation_cost: int


@dataclass(frozen=True)
class TreeSearchResult:
    best: SearchNode
    nodes: tuple[SearchNode, ...]
    total_cost: int
    budget: int
    unspent_budget: int
    depth_reached: int
    stop_reason: str


def _score(verifier: Callable[[str], float], answer: str) -> float:
    raw = float(verifier(answer))
    if not math.isfinite(raw):
        raise ValueError("verifier score must be finite")
    return max(0.0, min(1.0, raw))


def _candidate(answer: str, index: int, verifier: Callable[[str], float], cost: int) -> Candidate:
    if not isinstance(answer, str) or not answer.strip():
        answer = ""
    return Candidate(f"candidate-{index}", answer, _score(verifier, answer), cost)


def _best(candidates: list[Candidate]) -> Candidate:
    if not candidates:
        raise ValueError("no candidates were generated")
    # Stable tie-break: prefer the earliest candidate when verifier scores tie.
    return max(candidates, key=lambda item: (item.verifier_score, -int(item.candidate_id.split("-")[-1])))


def best_of_n(
    prompts: list[str],
    generator: Callable[[str, int], str],
    verifier: Callable[[str], float],
    *,
    budget: int,
    cost_per_candidate: int = 1,
) -> ScalingResult:
    """Generate a fixed number of independent candidates and choose by verifier."""
    if not isinstance(prompts, list) or not prompts or any(not isinstance(prompt, str) or not prompt.strip() for prompt in prompts):
        raise ValueError("prompts must be a non-empty list of non-empty strings")
    if not callable(generator) or not callable(verifier):
        raise TypeError("generator and verifier must be callable")
    for name, value in (("budget", budget), ("cost_per_candidate", cost_per_candidate)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    count = min(len(prompts), budget // cost_per_candidate)
    if count < 1:
        raise ValueError("budget cannot afford one candidate")
    candidates = [
        _candidate(generator(prompt, index), index + 1, verifier, cost_per_candidate)
        for index, prompt in enumerate(prompts[:count])
    ]
    total_cost = count * cost_per_candidate
    return ScalingResult(_best(candidates), tuple(candidates), total_cost, budget, budget - total_cost)


def self_consistency(
    prompts: list[str],
    generator: Callable[[str, int], str],
    verifier: Callable[[str], float],
    *,
    budget: int,
    cost_per_candidate: int = 1,
    answer_key: Callable[[str], str] | None = None,
) -> ConsensusResult:
    """Select the most frequent normalized answer, with verifier/ordinal tie-breaks."""
    result = best_of_n(
        prompts, generator, verifier, budget=budget, cost_per_candidate=cost_per_candidate,
    )
    normalize = answer_key or (lambda answer: " ".join(answer.casefold().split()))
    keys: list[str] = []
    for candidate in result.candidates:
        key = normalize(candidate.answer)
        if not isinstance(key, str) or not key.strip():
            raise ValueError("answer_key must return a non-empty string")
        keys.append(key.strip())
    counts = Counter(keys)
    max_votes = max(counts.values())
    winning_keys = {key for key, votes in counts.items() if votes == max_votes}
    winning_candidates = [
        candidate for candidate, key in zip(result.candidates, keys) if key in winning_keys
    ]
    selected = _best(winning_candidates)
    selected_key = keys[int(selected.candidate_id.split("-")[-1]) - 1]
    return ConsensusResult(
        selected=selected,
        candidates=result.candidates,
        normalized_answer=selected_key,
        vote_count=counts[selected_key],
        agreement_rate=counts[selected_key] / len(result.candidates),
        total_cost=result.total_cost,
        budget=budget,
        unspent_budget=result.unspent_budget,
    )


def adaptive_best_of_n(
    prompts: list[str],
    generator: Callable[[str, int], str],
    verifier: Callable[[str], float],
    *,
    budget: int,
    stop_score: float = 0.95,
    min_candidates: int = 1,
    cost_per_candidate: int = 1,
) -> AdaptiveScalingResult:
    """Sample sequentially and stop once a verifier threshold is reached."""
    if not isinstance(prompts, list) or not prompts or any(not isinstance(prompt, str) or not prompt.strip() for prompt in prompts):
        raise ValueError("prompts must be a non-empty list of non-empty strings")
    if not callable(generator) or not callable(verifier):
        raise TypeError("generator and verifier must be callable")
    for name, value in (("budget", budget), ("cost_per_candidate", cost_per_candidate), ("min_candidates", min_candidates)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if not isinstance(stop_score, (int, float)) or isinstance(stop_score, bool) or not math.isfinite(stop_score) or not 0 <= stop_score <= 1:
        raise ValueError("stop_score must be finite and between 0 and 1")
    max_candidates = min(len(prompts), budget // cost_per_candidate)
    if max_candidates < 1:
        raise ValueError("budget cannot afford one candidate")
    if min_candidates > max_candidates:
        raise ValueError("budget cannot afford min_candidates")

    candidates: list[Candidate] = []
    stop_reason = "candidate_or_budget_limit"
    for index, prompt in enumerate(prompts[:max_candidates]):
        candidate = _candidate(generator(prompt, index), index + 1, verifier, cost_per_candidate)
        candidates.append(candidate)
        if len(candidates) >= min_candidates and candidate.verifier_score >= stop_score:
            stop_reason = "verifier_threshold_reached"
            break
    spent = len(candidates) * cost_per_candidate
    result = ScalingResult(_best(candidates), tuple(candidates), spent, budget, budget - spent)
    return AdaptiveScalingResult(result, len(candidates) < max_candidates, stop_reason)


def bounded_beam_search(
    initial_state: str,
    expand: Callable[[str, int], Iterable[str]],
    verifier: Callable[[str], float],
    *,
    budget: int,
    beam_width: int = 2,
    branching_factor: int = 2,
    max_depth: int = 3,
    cost_per_node: int = 1,
    goal_score: float = 1.0,
) -> TreeSearchResult:
    """Run deterministic bounded beam search with explicit node and depth budgets."""
    if not isinstance(initial_state, str) or not initial_state.strip():
        raise ValueError("initial_state must be a non-empty string")
    if not callable(expand) or not callable(verifier):
        raise TypeError("expand and verifier must be callable")
    for name, value in (("budget", budget), ("beam_width", beam_width), ("branching_factor", branching_factor), ("max_depth", max_depth), ("cost_per_node", cost_per_node)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if not isinstance(goal_score, (int, float)) or isinstance(goal_score, bool) or not math.isfinite(goal_score) or not 0 <= goal_score <= 1:
        raise ValueError("goal_score must be finite and between 0 and 1")

    frontier: list[tuple[str, str | None]] = [(initial_state, None)]
    nodes: list[SearchNode] = []
    spent = 0
    depth_reached = 0
    stop_reason = "depth_limit_reached"
    for depth in range(1, max_depth + 1):
        next_frontier: list[tuple[str, str]] = []
        for parent_state, parent_id in frontier:
            if spent + cost_per_node > budget:
                stop_reason = "compute_budget_exhausted"
                break
            children = expand(parent_state, depth)
            if children is None or isinstance(children, (str, bytes)):
                raise TypeError("expand must return an iterable of states, not None or a single string")
            try:
                child_iterator = iter(children)
            except TypeError as exc:
                raise TypeError("expand must return an iterable of states") from exc
            produced = 0
            for child in child_iterator:
                if not isinstance(child, str) or not child.strip():
                    continue
                if produced >= branching_factor or spent + cost_per_node > budget:
                    break
                spent += cost_per_node
                produced += 1
                node_id = f"node-{len(nodes) + 1}"
                score = _score(verifier, child)
                node = SearchNode(node_id, parent_id, depth, child, score, cost_per_node)
                nodes.append(node)
                next_frontier.append((child, node_id))
                depth_reached = depth
                if score >= goal_score:
                    stop_reason = "goal_score_reached"
                    break
            if stop_reason == "goal_score_reached" or spent >= budget:
                break
        if stop_reason in {"goal_score_reached", "compute_budget_exhausted"} or spent >= budget:
            break
        if not next_frontier:
            stop_reason = "no_children"
            break
        # Beam ranking uses the same verifier on generated partial states.
        score_by_id = {node.node_id: node.verifier_score for node in nodes}
        next_frontier.sort(key=lambda item: (-score_by_id[item[1]], int(item[1].split("-")[-1])))
        frontier = next_frontier[:beam_width]
    if not nodes:
        raise ValueError("search generated no valid child states")
    best_node = max(nodes, key=lambda item: (item.verifier_score, -int(item.node_id.split("-")[-1])))
    return TreeSearchResult(
        best=best_node, nodes=tuple(nodes), total_cost=spent, budget=budget,
        unspent_budget=budget - spent, depth_reached=depth_reached, stop_reason=stop_reason,
    )
