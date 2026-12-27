#!/usr/bin/env python3
"""Reject machine-specific absolute paths in checked-in text artifacts."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
from typing import Iterable

TEXT_SUFFIXES = {".json", ".jsonl", ".md", ".txt", ".yml", ".yaml", ".toml", ".csv", ".dot"}
EXCLUDED_PARTS = {".git", ".venv", "venv", "build", "dist", "__pycache__", ".pytest_cache", ".mypy_cache"}
ABSOLUTE_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9])/(?:mnt/data|tmp/agentlab|home/oai|opt/pyvenv)/"),
    re.compile(r"(?<![A-Za-z0-9])[A-Z]:\\(?:Users|home|tmp)\\", re.IGNORECASE),
)


def iter_text_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if any(part in EXCLUDED_PARTS or part.endswith(".egg-info") for part in path.parts):
            continue
        yield path


def scan(root: Path) -> list[str]:
    issues: list[str] = []
    for path in iter_text_files(root):
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in ABSOLUTE_PATTERNS:
            for match in pattern.finditer(content):
                line = content.count("\n", 0, match.start()) + 1
                issues.append(f"{path.relative_to(root)}:{line}: machine-specific absolute path")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    issues = scan(root)
    if issues:
        print("Portability scan failed:")
        print("\n".join(f"- {item}" for item in issues))
        return 1
    print("Portability scan passed: no machine-specific paths in text artifacts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
