"""Static policy and syntax analysis for generated Python source."""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from .models import FactoryPolicy

BLOCKED_NAMES = {"eval", "exec", "compile", "__import__", "breakpoint"}
BLOCKED_ATTRIBUTES = {
    ("os", "system"), ("os", "popen"), ("subprocess", "run"), ("subprocess", "Popen"),
    ("socket", "socket"), ("urllib", "request"),
}


def dotted_name(node: ast.AST) -> tuple[str, ...]:
    parts: list[str] = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
    return tuple(reversed(parts))


class StaticPolicyAnalyzer:
    def __init__(self, policy: FactoryPolicy | None = None) -> None:
        self.policy = policy or FactoryPolicy()

    def analyze(self, root: str | Path, relative_paths: tuple[str, ...] | list[str]) -> dict[str, Any]:
        target = Path(root).resolve()
        findings: list[dict[str, Any]] = []
        python_files = [name for name in relative_paths if name.endswith(".py")]
        package_names = {Path(name).parts[1] for name in relative_paths
                         if name.startswith("src/") and len(Path(name).parts) > 2}
        for relative in python_files:
            path = (target / relative).resolve()
            try:
                path.relative_to(target)
            except ValueError:
                findings.append({"file": relative, "rule": "path-containment", "message": "source path escapes workspace"})
                continue
            is_test = relative.startswith("tests/")
            allowed = self.policy.allowed_test_imports if is_test else self.policy.allowed_source_imports
            try:
                raw = path.read_bytes()
                if len(raw) > self.policy.max_source_bytes:
                    findings.append({"file": relative, "rule": "source-size", "message": "source file exceeds size budget"})
                    continue
                tree = ast.parse(raw.decode("utf-8"), filename=relative)
            except (OSError, UnicodeDecodeError, SyntaxError) as exc:
                findings.append({"file": relative, "rule": "syntax-or-io", "message": str(exc)})
                continue
            for node in ast.walk(tree):
                imported = []
                if isinstance(node, ast.Import):
                    imported = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    if node.level and node.module in {"models", "policy", "scoring", "service", "cli"}:
                        imported = []  # a relative import from this generated package
                    else:
                        imported = [node.module]
                for module in imported:
                    is_generated_package = any(module == item or module.startswith(item + ".")
                                                for item in package_names)
                    if not is_generated_package and not any(module == item or module.startswith(item + ".") for item in allowed):
                        findings.append({"file": relative, "rule": "import-allowlist", "line": node.lineno,
                                         "message": f"blocked import: {module}"})
                if isinstance(node, ast.Call):
                    name = dotted_name(node.func)
                    if (isinstance(node.func, ast.Name) and node.func.id in BLOCKED_NAMES) or name in BLOCKED_ATTRIBUTES:
                        findings.append({"file": relative, "rule": "dangerous-call", "line": node.lineno,
                                         "message": f"blocked call: {'.'.join(name)}"})
        return {
            "passed": not findings,
            "python_files_scanned": len(python_files),
            "finding_count": len(findings),
            "findings": findings,
            "policy": {
                "allowed_source_imports": sorted(self.policy.allowed_source_imports),
                "allowed_test_imports": sorted(self.policy.allowed_test_imports),
                "blocked_names": sorted(BLOCKED_NAMES),
                "blocked_attributes": [".".join(item) for item in sorted(BLOCKED_ATTRIBUTES)],
            },
        }
