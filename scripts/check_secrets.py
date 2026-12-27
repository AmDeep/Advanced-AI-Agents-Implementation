"""Fail-closed scan for common accidentally committed credential formats.

This is a hygiene check, not a complete secret-detection engine. Use a hosted
secret scanner and rotate credentials that have ever been exposed.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

PATTERNS = {
    "Groq-style key": re.compile(r"gsk_[A-Za-z0-9]{20,}"),
    "OpenAI-style key": re.compile(r"(?<![A-Za-z0-9])s" + r"k-[A-Za-z0-9_-]{20,}"),
    "GitHub personal access token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    "AWS access key ID": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Bearer credential": re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~-]{24,}"),
    "Private key header": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "dist", "build", ".pytest_cache"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".sqlite3", ".db", ".zip"}


def scan(root: Path) -> list[str]:
    findings: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or any(part in SKIP_DIRS for part in path.parts) or path.suffix in SKIP_SUFFIXES:
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            findings.append(f"{path.relative_to(root)}: environment/credential file must not be packaged")
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for label, pattern in PATTERNS.items():
            if pattern.search(content):
                findings.append(f"{path.relative_to(root)}: possible {label}")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    findings = scan(root)
    if findings:
        print("Credential scan failed:")
        print("\n".join(f"- {item}" for item in findings))
        return 1
    print("Credential scan passed: repository root")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
