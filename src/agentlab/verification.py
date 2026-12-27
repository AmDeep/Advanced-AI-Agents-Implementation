"""Design-by-contract checks and finite-state invariant exploration."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Callable, Generic, Hashable, Iterable, TypeVar

S = TypeVar("S")
K = TypeVar("K", bound=Hashable)


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class Invariant(Generic[S]):
    name: str
    predicate: Callable[[S], bool]
    explanation: str


@dataclass(frozen=True)
class ExplorationResult:
    passed: bool
    visited_states: int
    counterexample: tuple[str, ...] | None
    detail: str


def require(condition: bool, message: str) -> None:
    """Raise a stable contract error if a precondition/postcondition is false."""
    if not condition:
        raise AssertionError(message)


def verify_state_invariants(
    initial: S,
    transitions: Callable[[S], Iterable[tuple[str, S]]],
    invariants: list[Invariant[S]],
    *,
    max_states: int = 10_000,
    state_key: Callable[[S], Hashable] | None = None,
) -> ExplorationResult:
    """Breadth-first exhaustive exploration with shortest counterexample traces.

    `state_key` should return a canonical, hashable representation when `repr`
    is not a reliable identity function for the state type. The checker is only
    as complete as the supplied finite transition relation and invariants.
    """
    if max_states < 1:
        raise ValueError("max_states must be positive")
    if any(not item.name.strip() for item in invariants):
        raise ValueError("invariant names must be non-empty")
    key_fn = state_key or (lambda state: repr(state))

    def key_of(state: S) -> Hashable:
        key = key_fn(state)
        try:
            hash(key)
        except TypeError as exc:
            raise TypeError("state_key must return a hashable value") from exc
        return key

    initial_key = key_of(initial)
    queue = deque([(initial, tuple())])
    seen: set[Hashable] = {initial_key}
    while queue:
        state, trace = queue.popleft()
        for invariant in invariants:
            try:
                passed = bool(invariant.predicate(state))
            except Exception as exc:
                return ExplorationResult(
                    False, len(seen), trace + (f"VIOLATION: {invariant.name}",),
                    f"Invariant predicate raised {type(exc).__name__}: {exc}",
                )
            if not passed:
                return ExplorationResult(
                    False, len(seen), trace + (f"VIOLATION: {invariant.name}",),
                    invariant.explanation,
                )
        try:
            next_states = list(transitions(state))
        except Exception as exc:
            return ExplorationResult(
                False, len(seen), trace + ("TRANSITION_ERROR",),
                f"Transition function raised {type(exc).__name__}: {exc}",
            )
        for label, next_state in next_states:
            if not isinstance(label, str) or not label:
                return ExplorationResult(False, len(seen), trace + ("INVALID_TRANSITION_LABEL",), "Transition labels must be non-empty strings")
            next_key = key_of(next_state)
            if next_key in seen:
                continue
            if len(seen) >= max_states:
                return ExplorationResult(
                    False, len(seen), trace + (label, "STATE_LIMIT_REACHED"),
                    f"State limit reached before exploring more than {max_states} unique states",
                )
            seen.add(next_key)
            queue.append((next_state, trace + (label,)))
    return ExplorationResult(True, len(seen), None, f"All {len(seen)} reachable states satisfy all invariants")


def verify_contract(name: str, check: Callable[[], None]) -> CheckResult:
    if not name.strip():
        raise ValueError("contract name must be non-empty")
    try:
        check()
        return CheckResult(name, True, "preconditions and postconditions satisfied")
    except AssertionError as exc:
        return CheckResult(name, False, str(exc))
    except Exception as exc:
        return CheckResult(name, False, f"unexpected {type(exc).__name__}: {exc}")
