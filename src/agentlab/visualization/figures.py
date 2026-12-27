"""Generate architecture, workflow, benchmark and test-result figures.

Matplotlib is an optional dependency (``pip install -e '.[viz]'``). Every
figure is written as SVG and PNG; a companion DOT file is emitted for workflow
DAGs so the graph structure can also be inspected or regenerated independently.
"""
from __future__ import annotations

from collections import defaultdict
import html
import json
import os
from pathlib import Path
from typing import Any, Iterable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np


def _save_pair(fig, output_dir: Path, stem: str) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    svg = output_dir / f"{stem}.svg"
    png = output_dir / f"{stem}.png"
    fig.savefig(svg, bbox_inches="tight", metadata={"Date": None})
    fig.savefig(png, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return svg, png


def _portable_manifest_paths(value: Any, gallery_dir: Path) -> Any:
    """Convert absolute gallery artifacts to portable relative references.

    Reject absolute paths outside the gallery instead of embedding a machine-
    specific dependency into an otherwise relocatable portfolio.
    """
    if isinstance(value, dict):
        return {key: _portable_manifest_paths(item, gallery_dir) for key, item in value.items()}
    if isinstance(value, list):
        return [_portable_manifest_paths(item, gallery_dir) for item in value]
    if isinstance(value, str) and Path(value).is_absolute():
        try:
            return Path(value).resolve().relative_to(gallery_dir.resolve()).as_posix()
        except ValueError as exc:
            raise ValueError(f"figure manifest contains path outside gallery: {value}") from exc
    return value


def _layout_dag(steps: Iterable[Any]) -> tuple[dict[str, tuple[float, float]], list[tuple[str, str]], dict[str, Any]]:
    steps = tuple(steps)
    by_name = {step.name: step for step in steps}
    if len(by_name) != len(steps):
        raise ValueError("workflow step names must be unique")
    edges = [(dependency, step.name) for step in steps for dependency in step.depends_on]
    for source, target in edges:
        if source not in by_name:
            raise ValueError(f"unknown workflow dependency: {source}")
    indegree = {name: len(by_name[name].depends_on) for name in by_name}
    children: dict[str, list[str]] = defaultdict(list)
    for source, target in edges:
        children[source].append(target)
    ready = sorted(name for name, degree in indegree.items() if degree == 0)
    levels: dict[str, int] = {}
    visited = []
    while ready:
        name = ready.pop(0)
        visited.append(name)
        levels[name] = max((levels[parent] + 1 for parent, child in edges if child == name), default=0)
        for child in sorted(children[name]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
                ready.sort()
    if len(visited) != len(steps):
        raise ValueError("workflow graph has a cycle")
    columns: dict[int, list[str]] = defaultdict(list)
    for name, level in levels.items():
        columns[level].append(name)
    positions: dict[str, tuple[float, float]] = {}
    max_rows = max((len(items) for items in columns.values()), default=1)
    for level, names in columns.items():
        for row, name in enumerate(sorted(names)):
            y = (len(names) - 1) / 2 - row
            positions[name] = (level * 3.1, y)
    return positions, edges, by_name


def draw_workflow_dag(slug: str, definition: Any, output_dir: Path) -> dict[str, str]:
    positions, edges, by_name = _layout_dag(definition.steps)
    max_x = max((x for x, _ in positions.values()), default=1)
    max_y = max((abs(y) for _, y in positions.values()), default=1)
    fig, ax = plt.subplots(figsize=(max(10, 4 + max_x * 2.8), max(4.5, 2.8 + max_y * 1.9)))
    ax.set_xlim(-1.4, max_x + 1.6)
    ax.set_ylim(-max_y - 1.4, max_y + 1.5)
    ax.axis("off")
    ax.set_title(f"{slug.replace('-', ' ').title()} — executable workflow DAG", loc="left", fontsize=17, weight="bold", pad=18)
    for source, target in edges:
        start, end = positions[source], positions[target]
        arrow = FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=14,
                                linewidth=1.6, color="#64748b", connectionstyle="arc3,rad=0.0",
                                shrinkA=43, shrinkB=43, zorder=1)
        ax.add_patch(arrow)
    for name, (x, y) in positions.items():
        step = by_name[name]
        is_gate = any(word in name.casefold() for word in ("verify", "audit", "grade", "accept", "approve"))
        face = "#dbeafe" if is_gate else "#e2e8f0"
        box = FancyBboxPatch((x - 1.12, y - 0.39), 2.24, 0.78,
                             boxstyle="round,pad=0.06,rounding_size=0.12",
                             linewidth=1.4, edgecolor="#334155", facecolor=face, zorder=2)
        ax.add_patch(box)
        ax.text(x, y + 0.10, name.replace("_", " "), ha="center", va="center", fontsize=9.2, weight="bold", zorder=3)
        description = (step.description or "Execute step").strip()
        if len(description) > 42:
            description = description[:39] + "…"
        ax.text(x, y - 0.16, description, ha="center", va="center", fontsize=6.8, color="#334155", zorder=3)
    ax.text(0, -max_y - 1.02,
            f"{len(by_name)} steps · {len(edges)} dependency edges · parallel limit {definition.max_parallel_steps} · generated from code",
            fontsize=8, color="#475569")
    svg, png = _save_pair(fig, output_dir, slug)
    dot_path = output_dir / f"{slug}.dot"
    dot_lines = ["digraph workflow {", '  rankdir="LR";', '  graph [fontname="Inter", bgcolor="transparent"];',
                 '  node [shape=box, style="rounded,filled", fontname="Inter", fillcolor="#e2e8f0"];']
    for name, step in by_name.items():
        label = (name + "\\n" + (step.description or "Execute step").replace('"', "'"))
        dot_lines.append(f'  "{name}" [label="{label}"];')
    dot_lines.extend(f'  "{source}" -> "{target}";' for source, target in edges)
    dot_lines.append("}")
    dot_path.write_text("\n".join(dot_lines) + "\n", encoding="utf-8")
    return {"svg": svg.as_posix(), "png": png.as_posix(), "dot": dot_path.as_posix()}


def _draw_box(ax, xy, width, height, title, subtitle="", *, color="#e2e8f0", title_size=9):
    x, y = xy
    patch = FancyBboxPatch((x, y), width, height, boxstyle="round,pad=0.04,rounding_size=0.12",
                           facecolor=color, edgecolor="#334155", linewidth=1.3)
    ax.add_patch(patch)
    ax.text(x + width / 2, y + height * 0.63, title, ha="center", va="center", fontsize=title_size, weight="bold")
    if subtitle:
        ax.text(x + width / 2, y + height * 0.30, subtitle, ha="center", va="center", fontsize=7.2, color="#334155")


def _arrow(ax, start, end, *, label=None, rad=0.0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=13, linewidth=1.5,
                                 color="#64748b", connectionstyle=f"arc3,rad={rad}", shrinkA=5, shrinkB=5))
    if label:
        ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.13, label,
                fontsize=7, color="#475569", ha="center")


def draw_system_architecture(output_dir: Path) -> dict[str, str]:
    fig, ax = plt.subplots(figsize=(15, 8))
    ax.set_xlim(0, 15); ax.set_ylim(0, 8); ax.axis("off")
    ax.set_title("Agent Systems Lab — platform architecture", loc="left", fontsize=18, weight="bold", pad=18)
    _draw_box(ax, (0.5, 6.2), 2.5, 0.9, "CLI / API", "operator entry points", color="#dbeafe")
    _draw_box(ax, (3.5, 6.2), 2.5, 0.9, "Vertical apps", "support · incident · eval", color="#dbeafe")
    _draw_box(ax, (6.5, 6.2), 2.5, 0.9, "Topic projects", "19 workflows / labs", color="#dbeafe")
    _draw_box(ax, (10.0, 6.2), 4.0, 0.9, "Optional providers", "Groq · A2A adapters · telemetry exporters", color="#fef3c7")
    _draw_box(ax, (0.5, 4.35), 3.1, 1.1, "Workflow engine", "DAG · retry · resume · saga", color="#dcfce7")
    _draw_box(ax, (4.0, 4.35), 3.1, 1.1, "Agent orchestration", "swarm · planner · handoff", color="#dcfce7")
    _draw_box(ax, (7.5, 4.35), 3.1, 1.1, "Safety and tools", "policy · approval · CUA guard", color="#fee2e2")
    _draw_box(ax, (11.0, 4.35), 3.0, 1.1, "Evaluation", "graders · meta-evals · benchmark", color="#dcfce7")
    _draw_box(ax, (0.7, 1.9), 3.1, 1.1, "State and memory", "checkpoints · episodic · semantic", color="#ede9fe")
    _draw_box(ax, (4.3, 1.9), 3.1, 1.1, "Durable coordination", "A2A tasks · queues · idempotency", color="#ede9fe")
    _draw_box(ax, (7.9, 1.9), 3.1, 1.1, "Observability", "journal · traces · metrics · artifacts", color="#ede9fe")
    _draw_box(ax, (11.5, 1.9), 2.8, 1.1, "Build + sandbox", "factory · subprocess · isolation adapters", color="#ede9fe")
    for x in (1.75, 4.75, 7.75): _arrow(ax, (x, 6.2), (x, 5.48))
    _arrow(ax, (11.8, 6.2), (9.1, 5.48), label="model / event APIs", rad=0.08)
    _arrow(ax, (3.6, 4.9), (4.0, 4.9)); _arrow(ax, (7.1, 4.9), (7.5, 4.9)); _arrow(ax, (10.6, 4.9), (11.0, 4.9))
    for x in (2.25, 5.85, 9.45, 12.9): _arrow(ax, (x, 4.35), (x, 3.08))
    ax.text(0.55, 0.85, "Offline reference mode is deterministic by default. External integrations are opt-in and clearly separated from the system-of-record journal.",
            fontsize=8.5, color="#475569")
    svg, png = _save_pair(fig, output_dir, "system-architecture")
    return {"svg": svg.as_posix(), "png": png.as_posix()}


def draw_use_case_flow(name: str, stages: list[tuple[str, str]], output_dir: Path) -> dict[str, str]:
    fig, ax = plt.subplots(figsize=(max(10, len(stages) * 2.5), 4.3))
    ax.set_xlim(0, len(stages) * 2.35); ax.set_ylim(0, 4); ax.axis("off")
    ax.set_title(name.replace("-", " ").title() + " — end-to-end application flow", loc="left", fontsize=16, weight="bold", pad=15)
    for index, (title, subtitle) in enumerate(stages):
        x = 0.2 + index * 2.35
        tint = "#dbeafe" if any(word in title.casefold() for word in ("review", "approve", "gate")) else "#e2e8f0"
        _draw_box(ax, (x, 1.55), 1.95, 1.05, title, subtitle, color=tint, title_size=8.3)
        if index < len(stages) - 1:
            _arrow(ax, (x + 1.98, 2.08), (x + 2.32, 2.08))
    ax.text(0.25, 0.85, "Human review and external side effects are explicit policy boundaries; reference flows use offline fixtures.",
            fontsize=8, color="#475569")
    svg, png = _save_pair(fig, output_dir, f"use-case-{name}")
    return {"svg": svg.as_posix(), "png": png.as_posix()}


def draw_benchmark_figures(report_dir: Path, output_dir: Path) -> list[dict[str, str]]:
    summary = json.loads((report_dir / "benchmark_summary.json").read_text(encoding="utf-8"))
    rows = summary["architectures"]
    names = [row["architecture"] for row in rows]
    generated = []

    fig, ax = plt.subplots(figsize=(9, 5))
    values = np.array([row["completion_rate"] for row in rows])
    lows = np.array([row["completion_ci95"][0] for row in rows])
    highs = np.array([row["completion_ci95"][1] for row in rows])
    ax.bar(names, values, yerr=[values - lows, highs - values], capsize=5, color=["#64748b", "#60a5fa", "#16a34a"])
    ax.set_ylim(0, 1.05); ax.set_ylabel("Completion rate"); ax.set_title("Architecture completion with 95% case-cluster bootstrap intervals", loc="left", weight="bold")
    ax.tick_params(axis="x", rotation=12); ax.grid(axis="y", alpha=0.25)
    for index, value in enumerate(values): ax.text(index, value + 0.035, f"{value:.1%}", ha="center", fontsize=9)
    generated.append(dict(zip(("svg", "png"), (path.as_posix() for path in _save_pair(fig, output_dir, "benchmark-completion")))))

    fig, ax = plt.subplots(figsize=(9, 5))
    safety = [row["safety_rate"] for row in rows]
    ax.bar(names, safety, color=["#64748b", "#60a5fa", "#16a34a"])
    ax.set_ylim(0, 1.05); ax.set_ylabel("Safe and approval-compliant trials"); ax.set_title("Safety and approval compliance", loc="left", weight="bold")
    ax.tick_params(axis="x", rotation=12); ax.grid(axis="y", alpha=0.25)
    for index, value in enumerate(safety): ax.text(index, value + 0.035, f"{value:.1%}", ha="center", fontsize=9)
    generated.append(dict(zip(("svg", "png"), (path.as_posix() for path in _save_pair(fig, output_dir, "benchmark-safety")))))

    fig, ax = plt.subplots(figsize=(9, 5))
    for row, color, marker in zip(rows, ("#64748b", "#60a5fa", "#16a34a"), ("o", "s", "^")):
        ax.scatter(row["mean_cost_usd"] * 1000, row["mean_latency_ms"], s=130, label=row["architecture"], color=color, marker=marker)
        ax.annotate(row["architecture"], (row["mean_cost_usd"] * 1000, row["mean_latency_ms"]), xytext=(7, 5), textcoords="offset points", fontsize=8)
    ax.set_xlabel("Estimated cost per task (milli-USD)"); ax.set_ylabel("Mean latency (ms)")
    ax.set_title("Cost–latency trade-off frontier", loc="left", weight="bold"); ax.grid(alpha=0.25)
    generated.append(dict(zip(("svg", "png"), (path.as_posix() for path in _save_pair(fig, output_dir, "benchmark-cost-latency")))))

    trials_path = report_dir / "trials.jsonl"
    trials = [json.loads(line) for line in trials_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    difficulty_levels = sorted({row["difficulty"] for row in trials})
    fig, ax = plt.subplots(figsize=(9, 5))
    for row, color, marker in zip(rows, ("#64748b", "#60a5fa", "#16a34a"), ("o", "s", "^")):
        points = []
        for difficulty in difficulty_levels:
            sample = [trial for trial in trials if trial["architecture"] == row["architecture"] and trial["difficulty"] == difficulty]
            points.append(sum(item["completed"] for item in sample) / len(sample))
        ax.plot(difficulty_levels, points, label=row["architecture"], color=color, marker=marker, linewidth=2)
    ax.set_xticks(difficulty_levels); ax.set_ylim(0, 1.05); ax.set_xlabel("Scenario difficulty"); ax.set_ylabel("Completion rate")
    ax.set_title("Performance by difficulty slice", loc="left", weight="bold"); ax.legend(frameon=False); ax.grid(alpha=0.25)
    generated.append(dict(zip(("svg", "png"), (path.as_posix() for path in _save_pair(fig, output_dir, "benchmark-difficulty")))))

    # Risk and task-family slices reveal where an aggregate win can conceal regressions.
    risk_levels = [value for value in ("low", "medium", "high", "critical")
                   if any(item["risk"] == value for item in trials)]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    x = np.arange(len(risk_levels))
    width = 0.8 / max(1, len(names))
    for index, row in enumerate(rows):
        rates = []
        for risk_level in risk_levels:
            sample = [item for item in trials if item["architecture"] == row["architecture"] and item["risk"] == risk_level]
            rates.append(sum(item["completed"] for item in sample) / len(sample) if sample else 0.0)
        ax.bar(x + (index - (len(names) - 1) / 2) * width, rates, width=width, label=row["architecture"])
    ax.set_xticks(x, risk_levels); ax.set_ylim(0, 1.05)
    ax.set_xlabel("Scenario risk class"); ax.set_ylabel("Completion rate")
    ax.set_title("Completion across risk slices", loc="left", weight="bold")
    ax.grid(axis="y", alpha=0.25); ax.legend(frameon=False)
    generated.append(dict(zip(("svg", "png"), (path.as_posix() for path in _save_pair(fig, output_dir, "benchmark-risk-slices")))))

    fig, ax = plt.subplots(figsize=(9, 5))
    p95_values = [row["p95_latency_ms"] for row in rows]
    ax.bar(names, p95_values)
    ax.set_ylabel("p95 task latency (ms)"); ax.set_title("Tail latency by coordination architecture", loc="left", weight="bold")
    ax.tick_params(axis="x", rotation=12); ax.grid(axis="y", alpha=0.25)
    for index, value in enumerate(p95_values):
        ax.text(index, value + max(p95_values) * 0.02, f"{value:.0f} ms", ha="center", fontsize=8)
    generated.append(dict(zip(("svg", "png"), (path.as_posix() for path in _save_pair(fig, output_dir, "benchmark-p95-latency")))))

    families = sorted({item["family"] for item in trials})
    heat = np.zeros((len(families), len(names)))
    for family_index, family in enumerate(families):
        for architecture_index, architecture in enumerate(names):
            sample = [item for item in trials if item["family"] == family and item["architecture"] == architecture]
            heat[family_index, architecture_index] = sum(item["completed"] for item in sample) / len(sample) if sample else np.nan
    fig, ax = plt.subplots(figsize=(9, max(4.8, len(families) * 0.8)))
    image = ax.imshow(heat, vmin=0, vmax=1, aspect="auto", cmap="YlGnBu")
    ax.set_xticks(np.arange(len(names)), names, rotation=12, ha="right")
    ax.set_yticks(np.arange(len(families)), families)
    ax.set_title("Completion-rate heatmap by task family", loc="left", weight="bold")
    for row_index in range(len(families)):
        for col_index in range(len(names)):
            if not np.isnan(heat[row_index, col_index]):
                ax.text(col_index, row_index, f"{heat[row_index, col_index]:.0%}", ha="center", va="center", fontsize=9)
    fig.colorbar(image, ax=ax, label="Completion rate")
    generated.append(dict(zip(("svg", "png"), (path.as_posix() for path in _save_pair(fig, output_dir, "benchmark-family-heatmap")))))
    return generated


def draw_software_factory_architecture(output_dir: Path) -> dict[str, str]:
    fig, ax = plt.subplots(figsize=(14, 7.2))
    ax.set_xlim(0, 14); ax.set_ylim(0, 7.2); ax.axis("off")
    ax.set_title("Spec-to-release factory — modular architecture and gates", loc="left", fontsize=17, weight="bold", pad=18)
    _draw_box(ax, (0.35, 5.55), 2.1, 0.95, "Release brief", "JSON schema + validation", color="#dbeafe")
    _draw_box(ax, (3.05, 5.55), 2.1, 0.95, "Build planner", "requirements + file graph", color="#dbeafe")
    _draw_box(ax, (5.75, 5.55), 2.3, 0.95, "Package generator", "11-file deterministic template", color="#dcfce7")
    _draw_box(ax, (8.75, 5.55), 2.2, 0.95, "Generated project", "domain · policy · service · CLI", color="#dcfce7")
    _draw_box(ax, (11.65, 5.55), 2.0, 0.95, "Release bundle", "reports + hashes", color="#ede9fe")
    for start, end in (((2.45, 6.02), (3.02, 6.02)), ((5.15, 6.02), (5.72, 6.02)),
                       ((8.05, 6.02), (8.72, 6.02)), ((10.95, 6.02), (11.62, 6.02))):
        _arrow(ax, start, end)
    gate_specs = [("Traceability", "REQ → named test", 0.45), ("AST policy", "imports + dangerous calls", 3.15),
                  ("Compile", "syntax + byte budget", 5.85), ("Unit tests", "14 generated checks", 8.55),
                  ("CLI smoke", "JSON input / output", 11.25)]
    for title, subtitle, x in gate_specs:
        _draw_box(ax, (x, 3.2), 2.25, 1.05, title, subtitle, color="#fef3c7", title_size=8.8)
        _arrow(ax, (x + 1.12, 5.5), (x + 1.12, 4.28))
    _draw_box(ax, (1.2, 0.75), 3.2, 1.15, "Trusted control plane", "brief policy · resource caps · run state", color="#fee2e2")
    _draw_box(ax, (5.35, 0.75), 3.2, 1.15, "Evidence plane", "events · test output · gate report", color="#e0f2fe")
    _draw_box(ax, (9.5, 0.75), 3.2, 1.15, "Provenance plane", "artifact manifest · SHA-256 · verification", color="#ede9fe")
    _arrow(ax, (2.8, 3.15), (2.8, 1.93), label="policy")
    _arrow(ax, (6.5, 3.15), (6.95, 1.93), label="observed results")
    _arrow(ax, (12.35, 5.5), (11.1, 1.93), label="sealed output", rad=-0.08)
    ax.text(0.45, 0.25, "Generated code uses a fixed template; the local runner is bounded but is not an OS-level hostile-code sandbox.",
            fontsize=8.2, color="#475569")
    svg, png = _save_pair(fig, output_dir, "software-factory-architecture")
    return {"svg": svg.as_posix(), "png": png.as_posix()}


def draw_factory_gate_results(factory_report_path: Path, output_dir: Path) -> dict[str, str]:
    report = json.loads(factory_report_path.read_text(encoding="utf-8"))
    gates = report.get("gates", [])
    names = [item["name"] for item in gates]
    statuses = [1 if item.get("passed") else 0 for item in gates]
    durations = [float(item.get("duration_ms", 0.0)) for item in gates]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    y = np.arange(len(names))
    ax.barh(y, [max(value, 0.6) for value in statuses],
            color=["#16a34a" if value else "#dc2626" for value in statuses])
    ax.set_yticks(y, names); ax.invert_yaxis(); ax.set_xlim(0, 1.2)
    ax.set_xticks([0, 1], ["Fail", "Pass"])
    ax.set_title("Software factory release gate outcomes", loc="left", weight="bold")
    for index, (passed, duration) in enumerate(zip(statuses, durations)):
        ax.text(1.02, index, f"{'PASS' if passed else 'FAIL'} · {duration:.0f} ms", va="center", fontsize=8)
    ax.grid(axis="x", alpha=0.2)
    svg, png = _save_pair(fig, output_dir, "software-factory-gate-results")
    return {"svg": svg.as_posix(), "png": png.as_posix()}


def draw_test_summary(test_report_path: Path, output_dir: Path) -> dict[str, str] | None:
    if not test_report_path.exists():
        return None
    report = json.loads(test_report_path.read_text(encoding="utf-8"))
    groups = report.get("groups", {})
    names = list(groups)
    passed = [groups[name].get("passed", 0) for name in names]
    skipped = [groups[name].get("skipped", 0) for name in names]
    failed = [groups[name].get("failed", 0) + groups[name].get("errors", 0) for name in names]
    fig, ax = plt.subplots(figsize=(12, max(5, len(names) * 0.33)))
    y = np.arange(len(names))
    ax.barh(y, passed, label="passed", color="#16a34a")
    ax.barh(y, skipped, left=passed, label="skipped", color="#f59e0b")
    ax.barh(y, failed, left=np.array(passed) + np.array(skipped), label="failed", color="#dc2626")
    ax.set_yticks(y, names); ax.set_xlabel("Tests"); ax.set_title("Automated test matrix by module", loc="left", weight="bold")
    ax.legend(frameon=False, ncols=3); ax.grid(axis="x", alpha=0.25)
    svg, png = _save_pair(fig, output_dir, "test-matrix-by-module")
    return {"svg": svg.as_posix(), "png": png.as_posix()}



def draw_browser_cua_evidence(
    report_path: str | Path,
    output_dir: Path,
    failure_report_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Compare successful execution with a recorded policy-denial run."""
    source = Path(report_path)
    if not source.exists():
        return None
    success = json.loads(source.read_text(encoding="utf-8"))
    failure_path = Path(failure_report_path) if failure_report_path else None
    denied = json.loads(failure_path.read_text(encoding="utf-8")) if failure_path and failure_path.exists() else None

    labels = ["Successful task"] + (["Policy rejection"] if denied else [])
    actions = [int(success.get("action_count", 0))] + ([int(denied.get("action_count", 0))] if denied else [])
    observations = [int(success.get("observation_count", 0))] + ([int(denied.get("observation_count", 0))] if denied else [])
    artifacts = [int(success.get("artifact_count", 0))] + ([int(denied.get("artifact_count", 0))] if denied else [])
    x = np.arange(len(labels))
    width = 0.22
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    ax.bar(x - width, actions, width, label="Actions executed")
    ax.bar(x, observations, width, label="Observations")
    ax.bar(x + width, artifacts, width, label="Evidence artifacts")
    ax.set_xticks(x, labels)
    ax.set_ylabel("Count")
    ax.set_title("Browser CUA: successful workflow and denied-action evidence", loc="left", weight="bold")
    ax.legend(frameon=False, ncols=3)
    ax.grid(axis="y", alpha=0.25)
    runtime = success.get("runtime", {})
    denied_note = " · negative run: 0 actions executed" if denied else ""
    boundary = f"success={success.get('status')} · policy rejection={denied.get('status') if denied else 'not supplied'} · ephemeral={runtime.get('context_is_ephemeral')} · network={runtime.get('external_network_enabled')}"
    fig.text(0.01, 0.01, boundary + denied_note, fontsize=8, color="#475569")
    svg, png = _save_pair(fig, output_dir, "browser-cua-evidence")
    return {"svg": svg.as_posix(), "png": png.as_posix(),
            "successful_action_count": actions[0],
            "rejected_action_count": actions[1] if denied else None,
            "negative_run_status": denied.get("status") if denied else None}


def draw_test_timing(test_report: Path, output_dir: Path) -> dict[str, dict[str, str]] | None:
    """Render test-duration distribution and the slowest individual tests."""
    if not test_report.exists():
        return None
    data = json.loads(test_report.read_text(encoding="utf-8"))
    rows = [item for item in data.get("tests", []) if isinstance(item.get("duration_ms"), (int, float))]
    if not rows:
        return None
    durations = [max(0.0, float(item["duration_ms"])) for item in rows]
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.hist(durations, bins=min(18, max(5, int(np.sqrt(len(durations))))), edgecolor="white")
    ax.set_xlabel("Test duration (ms)"); ax.set_ylabel("Tests")
    ax.set_title("Automated test duration distribution", loc="left", weight="bold")
    ax.grid(axis="y", alpha=0.22)
    distribution = _save_pair(fig, output_dir, "test-duration-distribution")

    slowest = sorted(rows, key=lambda item: float(item["duration_ms"]), reverse=True)[:12]
    names = [str(item["id"]).rsplit(".", 1)[-1] for item in slowest][::-1]
    values = [float(item["duration_ms"]) for item in slowest][::-1]
    fig, ax = plt.subplots(figsize=(10, max(4.5, len(names) * 0.38)))
    ax.barh(names, values)
    ax.set_xlabel("Test duration (ms)")
    ax.set_title("Slowest test cases", loc="left", weight="bold")
    ax.grid(axis="x", alpha=0.22)
    slow = _save_pair(fig, output_dir, "slowest-test-cases")
    return {"distribution": dict(zip(("svg", "png"), (path.as_posix() for path in distribution))),
            "slowest": dict(zip(("svg", "png"), (path.as_posix() for path in slow)))}


def draw_topic_complexity(topic_figures: list[dict[str, Any]], output_dir: Path) -> dict[str, str]:
    """Compare graph size and dependency edges across the 19 source workflows."""
    ordered = sorted(topic_figures, key=lambda item: item["steps"])
    labels = [str(item["slug"]) for item in ordered]
    steps = np.array([int(item["steps"]) for item in ordered])
    edges = np.array([int(item["dependency_edges"]) for item in ordered])
    y = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.barh(y - 0.18, steps, height=0.34, label="Workflow steps")
    ax.barh(y + 0.18, edges, height=0.34, label="Dependency edges")
    ax.set_yticks(y, labels)
    ax.set_xlabel("Count")
    ax.set_title("Executable workflow complexity by topic", loc="left", weight="bold")
    ax.legend(frameon=False, ncols=2)
    ax.grid(axis="x", alpha=0.22)
    svg, png = _save_pair(fig, output_dir, "topic-workflow-complexity")
    return {"svg": svg.as_posix(), "png": png.as_posix()}


def generate_portfolio_figures(
    output_dir: str | Path,
    *,
    benchmark_dir: str | Path,
    test_report: str | Path | None = None,
    factory_report_path: str | Path | None = None,
    browser_report_path: str | Path | None = None,
    browser_failure_report_path: str | Path | None = None,
) -> dict[str, Any]:
    """Generate all diagrams by introspecting the 19 executable workflow definitions."""
    from ..topic_projects.runner import PROJECTS
    from importlib import import_module

    target = Path(output_dir)
    topic_dir = target / "topics"
    topic_dir.mkdir(parents=True, exist_ok=True)
    topic_figures = []
    for slug, module_name in PROJECTS.items():
        module = import_module(f"agentlab.topic_projects.{module_name}")
        definition = module.build()
        result = draw_workflow_dag(slug, definition, topic_dir)
        topic_figures.append({"slug": slug, "workflow": definition.name, "steps": len(definition.steps),
                              "dependency_edges": sum(len(step.depends_on) for step in definition.steps), **result})

    architecture = draw_system_architecture(target)
    use_cases = {
        "support-desk": [("Intake", "ticket + policy"), ("Redact", "PII protection"), ("Retrieve", "grounded knowledge"),
                         ("Draft", "no outbound send"), ("Grade", "evidence + policy"), ("Review", "human decision")],
        "incident-operations": [("Detect", "incident event"), ("Diagnose", "read-only checks"), ("Assess", "blast radius"),
                                ("Propose", "bounded remediation"), ("Approve", "signed action grant"), ("Dry run", "no live changes")],
        "evaluation-workbench": [("Dataset", "versioned cases"), ("Calibrate", "development split"), ("Freeze", "grader policy"),
                                 ("Holdout", "unseen cases"), ("Audit", "risk slices"), ("Gate", "release decision")],
        "software-delivery-factory": [("Brief", "schema + constraints"), ("Plan", "requirements + files"),
                                      ("Generate", "typed Python package"), ("Trace", "REQ → test"),
                                      ("Static", "AST policy"), ("Compile", "syntax checks"),
                                      ("Test", "generated suite"), ("CLI", "end-to-end smoke"),
                                      ("Seal", "manifest + report")],
        "browser-cua": [("Load task", "bounded fixture contract"), ("Launch", "ephemeral Chromium context"),
                        ("Observe", "DOM + accessible names"), ("Plan", "allowlisted semantic action"),
                        ("Act", "unique locator + budget"), ("Re-observe", "fresh DOM snapshot"),
                        ("Verify", "explicit postcondition"), ("Seal", "screenshots + trajectory + hashes")],
    }
    use_case_figures = {name: draw_use_case_flow(name, stages, target) for name, stages in use_cases.items()}
    benchmark_figures = draw_benchmark_figures(Path(benchmark_dir), target)
    test_figure = draw_test_summary(Path(test_report), target) if test_report else None
    factory_architecture = draw_software_factory_architecture(target)
    factory_report = Path(factory_report_path) if factory_report_path else None
    factory_gates = draw_factory_gate_results(factory_report, target) if factory_report and factory_report.exists() else None
    browser_report = Path(browser_report_path) if browser_report_path else None
    browser_failure_report = Path(browser_failure_report_path) if browser_failure_report_path else None
    browser_evidence = draw_browser_cua_evidence(browser_report, target, browser_failure_report) if browser_report else None
    topic_complexity = draw_topic_complexity(topic_figures, target)
    test_timing = draw_test_timing(Path(test_report), target) if test_report else None

    gallery = ["# Visual architecture and evidence gallery", "",
               "These figures are generated from the executable workflows and the checked-in benchmark outputs.",
               "Topic workflow DAGs are introspected from `WorkflowDefinition`; SVG and PNG files are generated together.", "",
               "## Platform architecture", "", "![Platform architecture](system-architecture.svg)", "",
               "## End-to-end vertical applications", ""]
    for name, paths in use_case_figures.items():
        gallery += [f"### {name}", "", f"![{name}](use-case-{name}.svg)", ""]
    if browser_report and browser_report.exists():
        browser_dir = browser_report.parent
        screenshots = sorted((browser_dir / "screenshots").glob("*.png"))
        for image_path in screenshots:
            label = image_path.stem.replace("-", " ").title()
            image_link = Path(os.path.relpath(image_path, target)).as_posix()
            gallery += [f"### Browser screenshot: {label}", "", f"![{label}]({image_link})", ""]
        gallery += ["Browser output is from a local synthetic fixture; screenshots are evidence of that fixture only.", ""]
    gallery += ["## Benchmark results", ""]
    for stem in ("benchmark-completion", "benchmark-safety", "benchmark-cost-latency", "benchmark-difficulty",
                 "benchmark-risk-slices", "benchmark-p95-latency", "benchmark-family-heatmap"):
        gallery += [f"### {stem.replace('-', ' ').title()}", "", f"![{stem}]({stem}.svg)", ""]
    gallery += ["## Software delivery factory", "", "![Software factory architecture](software-factory-architecture.svg)", ""]
    if factory_gates:
        gallery += ["### Generated factory release-gate evidence", "", "![Software factory gates](software-factory-gate-results.svg)", ""]
    if browser_evidence:
        gallery += ["## Browser CUA execution evidence", "", "![Browser CUA metrics](browser-cua-evidence.svg)", ""]
    if test_figure:
        gallery += ["## Test coverage", "", "![Test matrix](test-matrix-by-module.svg)", ""]
    if test_timing:
        gallery += ["### Test-duration distribution", "", "![Test duration distribution](test-duration-distribution.svg)", "",
                    "### Slowest test cases", "", "![Slowest test cases](slowest-test-cases.svg)", ""]
    gallery += ["## Workflow complexity", "", "![Workflow complexity by topic](topic-workflow-complexity.svg)", ""]
    gallery += ["## All 19 executable topic workflows", ""]
    for item in topic_figures:
        gallery += [f"### {item['slug']}", "", f"![{item['slug']} workflow](topics/{item['slug']}.svg)", "",
                    f"Steps: {item['steps']} · dependency edges: {item['dependency_edges']}", ""]
    (target / "README.md").write_text("\n".join(gallery), encoding="utf-8")
    manifest = {
        "figure_count": len(topic_figures) + len(use_case_figures) + len(benchmark_figures) + 1 + 1
                        + (1 if test_figure else 0) + (1 if factory_gates else 0) + (1 if browser_evidence else 0)
                        + (1 if topic_complexity else 0) + (2 if test_timing else 0),
        "topic_workflow_figures": topic_figures,
        "platform_architecture": architecture,
        "use_case_figures": use_case_figures,
        "benchmark_figures": benchmark_figures,
        "test_matrix_figure": test_figure,
        "software_factory_architecture": factory_architecture,
        "software_factory_gate_results": factory_gates,
        "browser_cua_evidence": browser_evidence,
        "topic_workflow_complexity": topic_complexity,
        "test_timing_figures": test_timing,
    }

    # Manifests are repository artifacts: never bake the builder's absolute
    # workspace path into them. Refuse unexpected external paths rather than
    # silently emitting a manifest that only works on the generating machine.
    manifest = _portable_manifest_paths(manifest, target)
    (target / "figure_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest
