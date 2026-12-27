"""Provider interfaces, deterministic inference, and optional Groq integration."""
from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Protocol, Sequence


class ModelError(RuntimeError):
    """Raised when a model provider cannot complete a request."""


class BudgetExceeded(ModelError):
    """Raised when a request would exceed its configured token or cost budget."""


@dataclass(frozen=True)
class Message:
    role: str
    content: str

    def __post_init__(self) -> None:
        if self.role not in {"system", "developer", "user", "assistant", "tool"}:
            raise ValueError(f"unsupported message role: {self.role!r}")
        if not isinstance(self.content, str):
            raise TypeError("message content must be a string")


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    provider: str

    def __post_init__(self) -> None:
        if self.input_tokens < 0 or self.output_tokens < 0:
            raise ValueError("token usage cannot be negative")


class ModelProvider(Protocol):
    name: str

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 256) -> Completion: ...


def estimate_tokens(text: str) -> int:
    """Approximate tokens using a conservative character heuristic.

    This is not a substitute for the tokenizer of a specific provider/model.
    """
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


class DeterministicProvider:
    """Offline rule engine for reproducible demos; it is not a language model."""

    name = "deterministic"

    def __init__(self, model: str = "agentlab-rule-engine") -> None:
        self.model = model

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 256) -> Completion:
        if not messages:
            raise ModelError("At least one message is required")
        if max_tokens < 1:
            raise ValueError("max_tokens must be positive")
        prompt = "\n".join(f"{message.role}: {message.content}" for message in messages)
        text = self._respond(messages[-1].content)
        words = text.split()
        if len(words) > max_tokens:
            text = " ".join(words[:max_tokens])
        return Completion(
            text=text,
            model=self.model,
            input_tokens=estimate_tokens(prompt),
            output_tokens=estimate_tokens(text),
            provider=self.name,
        )

    @staticmethod
    def _respond(prompt: str) -> str:
        p = prompt.strip()
        low = p.lower()
        if not p:
            return "No task supplied; request is empty."
        if "acceptance criteria" in low or "specification" in low:
            return "Acceptance criteria identified. Plan: validate inputs, execute bounded steps, verify invariants, and report evidence."
        if "summar" in low or "distill" in low:
            sentences = re.split(r"(?<=[.!?])\s+", p)
            return "Distilled memory: " + " ".join(sentences[:2])
        if "plan" in low or "decompose" in low:
            return "1. Clarify objective. 2. Split into independently verifiable tasks. 3. Execute within budget. 4. Check results."
        if "verify" in low or "grade" in low:
            return "Verification result: PASS for the stated local checks; external correctness still requires domain review."
        if "hello" in low:
            return "Hello. The local agent runtime is ready."
        return f"Processed task: {p[:220]}"


class GroqProvider:
    """Optional Groq adapter. Requires `pip install -e '.[groq]'` and GROQ_API_KEY."""

    name = "groq"

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        *,
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
    ) -> None:
        self.model = model or os.getenv("AGENTLAB_GROQ_MODEL", "llama-3.3-70b-versatile")
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ModelError("GROQ_API_KEY is missing; set it in the process environment")
        if timeout_seconds <= 0 or max_retries < 0:
            raise ValueError("timeout_seconds must be positive and max_retries non-negative")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def complete(self, messages: Sequence[Message], *, max_tokens: int = 256) -> Completion:
        if not messages:
            raise ModelError("At least one message is required")
        if max_tokens < 1:
            raise ValueError("max_tokens must be positive")
        try:
            from groq import Groq  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ModelError("Groq SDK is not installed. Run: pip install -e '.[groq]'") from exc
        try:
            client = Groq(
                api_key=self.api_key,
                timeout=self.timeout_seconds,
                max_retries=self.max_retries,
            )
            result = client.chat.completions.create(
                model=self.model,
                messages=[{"role": message.role, "content": message.content} for message in messages],
                max_tokens=max_tokens,
                temperature=0,
            )
            if not result.choices:
                raise ModelError("Groq returned no completion choices")
            choice = result.choices[0]
            usage = result.usage
            return Completion(
                text=choice.message.content or "",
                model=result.model,
                input_tokens=getattr(usage, "prompt_tokens", 0) or 0,
                output_tokens=getattr(usage, "completion_tokens", 0) or 0,
                provider=self.name,
            )
        except ModelError:
            raise
        except Exception as exc:  # SDK versions expose several transport/API exception classes.
            from .observability import redact_secrets
            detail = redact_secrets(f"{type(exc).__name__}: {exc}")
            raise ModelError(f"Groq request failed: {detail}") from exc


def provider_from_env() -> ModelProvider:
    """Use Groq only when explicitly configured; otherwise use offline inference."""
    if os.getenv("GROQ_API_KEY"):
        return GroqProvider()
    return DeterministicProvider()
