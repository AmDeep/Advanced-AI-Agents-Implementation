"""Build a clean, deterministic-content source ZIP (timestamps remain zip metadata)."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import zipfile

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "build", "dist", "htmlcov", ".tox", ".nox", ".coverage_cache", "agent_systems_lab.egg-info", "agent_systems_lab.egg-info"}
SKIP_SUFFIXES = {".pyc", ".pyo"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1].with_suffix(".zip"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    files = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix in SKIP_SUFFIXES or path == output:
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            raise SystemExit(f"refusing to package environment/credential file: {path.relative_to(root)}")
        files.append(path)
    files.sort(key=lambda item: item.relative_to(root).as_posix())
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            relative = Path("agent-systems-portfolio") / path.relative_to(root)
            archive.write(path, relative.as_posix())
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(f"archive={output}")
    print(f"files={len(files)}")
    print(f"size_bytes={output.stat().st_size}")
    print(f"sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
