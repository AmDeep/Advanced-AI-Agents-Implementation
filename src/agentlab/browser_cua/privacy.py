"""Privacy-aware text redaction before browser observations enter traces."""
from __future__ import annotations

import re


class BrowserTextRedactor:
    PATTERNS = (
        re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
        re.compile(r"\b(?:\+?1[ .-]?)?(?:\(?\d{3}\)?[ .-]?)\d{3}[ .-]?\d{4}\b"),
        re.compile(r"\b(?:sk-[A-Za-z0-9_-]{12,}|Bearer\s+[A-Za-z0-9._~-]{12,})\b", re.IGNORECASE),
    )

    def redact(self, text: str) -> tuple[str, int]:
        count = 0
        result = text
        for pattern in self.PATTERNS:
            result, replacements = pattern.subn("[REDACTED]", result)
            count += replacements
        return result, count
