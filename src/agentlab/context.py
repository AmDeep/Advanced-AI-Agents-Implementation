"""Priority-aware context packing with protected constraints and loss accounting."""
from __future__ import annotations

from dataclasses import dataclass
from .runtime import estimate_tokens


@dataclass(frozen=True)
class ContextItem:
    item_id: str
    text: str
    priority: int = 50
    protected: bool = False
    category: str = "evidence"


@dataclass(frozen=True)
class CompactionResult:
    text: str
    included_ids: tuple[str, ...]
    omitted_ids: tuple[str, ...]
    estimated_tokens: int
    budget: int


class ContextManager:
    """Pack the highest-priority complete items; never silently truncate items."""

    def compact(self, items: list[ContextItem], *, token_budget: int) -> CompactionResult:
        if token_budget < 1:
            raise ValueError("token_budget must be positive")
        ids = [item.item_id for item in items]
        if any(not item_id.strip() for item_id in ids) or len(ids) != len(set(ids)):
            raise ValueError("context item IDs must be non-empty and unique")
        if any(not isinstance(item.text, str) for item in items):
            raise TypeError("context item text must be strings")
        if any(not isinstance(item.priority, int) for item in items):
            raise TypeError("context priority must be an integer")
        protected = [item for item in items if item.protected]
        optional = sorted((item for item in items if not item.protected), key=lambda item: (-item.priority, item.item_id))

        def render(candidate: list[ContextItem]) -> str:
            ordered = sorted(candidate, key=lambda item: (not item.protected, -item.priority, item.item_id))
            return "\n".join(f"[{item.category}:{item.item_id}] {item.text}" for item in ordered)

        selected = list(protected)
        protected_cost = estimate_tokens(render(selected)) if selected else 0
        if protected_cost > token_budget:
            raise ValueError(f"protected context needs {protected_cost} tokens, budget is {token_budget}")
        for item in optional:
            candidate = selected + [item]
            if estimate_tokens(render(candidate)) <= token_budget:
                selected.append(item)
        selected.sort(key=lambda item: (not item.protected, -item.priority, item.item_id))
        text = render(selected)
        included = {item.item_id for item in selected}
        omitted = tuple(item.item_id for item in items if item.item_id not in included)
        return CompactionResult(text, tuple(item.item_id for item in selected), omitted, estimate_tokens(text), token_budget)
