"""Build the checked-in multi-file factory project and print its gate results."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agentlab.factory import ProjectFile, SoftwareFactory  # noqa: E402
from agentlab.specs import ProjectBrief  # noqa: E402


def main() -> int:
    project = ROOT / "examples" / "projects" / "factory-counter"
    brief = ProjectBrief.from_dict(json.loads((project / "brief.json").read_text(encoding="utf-8")))
    files = [
        ProjectFile(path.relative_to(project).as_posix(), path.read_text(encoding="utf-8"))
        for path in sorted(project.rglob("*.py"))
    ]
    result = SoftwareFactory().build_project(
        brief, files, ROOT / "reports" / "factory_counter" / "latest", require_tests=True, overwrite=True
    )
    print(json.dumps({
        "accepted": result.accepted,
        "files": list(result.files_written),
        "compile_ok": result.compile_ok,
        "tests_ok": result.tests_ok,
        "test_output": result.test_output,
        "gates": result.gates,
        "manifest": result.manifest_path,
    }, indent=2))
    return 0 if result.accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
