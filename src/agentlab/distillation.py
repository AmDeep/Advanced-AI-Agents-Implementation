"""Conservative, provenance-aware episodic-to-semantic memory distillation."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import re
from .memory import PersistentMemory


@dataclass(frozen=True)
class DistilledFact:
    text: str
    source_record_ids: tuple[int, ...]
    confidence: float
    requires_human_review: bool = True


def _normalize(text: str) -> str:
    value = text.casefold().strip()
    value = re.sub(r"\s+", " ", value)
    return value.rstrip(".!? ")


def distill_repeated_patterns(
    memory: PersistentMemory,
    *,
    minimum_frequency: int = 2,
    session_ids: set[str] | None = None,
) -> list[DistilledFact]:
    """Promote repeated exact/normalized patterns into reviewable fact candidates.

    Scoping by session IDs is recommended for multi-user stores to avoid cross-
    tenant or cross-user memory leakage. No fact is automatically trusted.
    """
    if minimum_frequency < 2:
        raise ValueError("minimum_frequency must be at least two to avoid one-off promotion")
    records = memory.all_sessions(kind="episode")
    if session_ids is not None:
        records = [record for record in records if record.session_id in session_ids]
    grouped: dict[str, list[int]] = defaultdict(list)
    display: dict[str, str] = {}
    for record in records:
        key = _normalize(record.content)
        if not key:
            continue
        grouped[key].append(record.record_id)
        display.setdefault(key, record.content.strip())
    total = max(1, len(records))
    facts = [
        DistilledFact(
            text=display[key], source_record_ids=tuple(ids),
            confidence=round(len(ids) / total, 3), requires_human_review=True,
        )
        for key, ids in grouped.items() if len(ids) >= minimum_frequency
    ]
    return sorted(facts, key=lambda fact: (-len(fact.source_record_ids), fact.text.casefold()))


def promote_distilled_fact(
    memory: PersistentMemory,
    fact: DistilledFact,
    *,
    approved_by: str | None = None,
    session_id: str = "semantic-memory",
) -> int:
    """Persist a semantic fact only after explicit human approval."""
    if not approved_by or not approved_by.strip():
        raise PermissionError("semantic memory promotion requires an approving identity")
    if not fact.text.strip() or len(fact.source_record_ids) < 2:
        raise ValueError("fact must contain text and at least two source records")
    return memory.add(
        session_id, fact.text, kind="semantic",
        metadata={
            "source_record_ids": list(fact.source_record_ids),
            "confidence": fact.confidence,
            "approved_by": approved_by,
            "requires_human_review": False,
        },
    )
