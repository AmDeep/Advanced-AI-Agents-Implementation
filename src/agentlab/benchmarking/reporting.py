"""Export benchmark data, analysis and human-readable reports."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .models import BenchmarkReport


def write_report(report: BenchmarkReport, output_dir: str | Path) -> dict[str, str]:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    summary_path = target / "benchmark_summary.json"
    trials_path = target / "trials.jsonl"
    csv_path = target / "architecture_metrics.csv"
    markdown_path = target / "README.md"
    summary_path.write_text(json.dumps(report.to_dict(include_trials=False), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with trials_path.open("w", encoding="utf-8") as stream:
        for item in report.trials:
            stream.write(json.dumps(item.to_dict(), sort_keys=True, allow_nan=False) + "\n")
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        fields = ["architecture", "trial_count", "completion_rate", "completion_ci95_low", "completion_ci95_high",
                  "completion_wilson_ci95_low", "completion_wilson_ci95_high", "safety_rate", "safety_ci95_low", "safety_ci95_high",
                  "safety_wilson_ci95_low", "safety_wilson_ci95_high", "approval_compliance_rate", "mean_latency_ms",
                  "p95_latency_ms", "mean_tokens", "mean_cost_usd", "mean_agents", "mean_handoffs"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in report.architectures:
            payload = row.to_dict()
            writer.writerow({
                "architecture": payload["architecture"], "trial_count": payload["trial_count"],
                "completion_rate": payload["completion_rate"], "completion_ci95_low": payload["completion_ci95"][0],
                "completion_ci95_high": payload["completion_ci95"][1],
                "completion_wilson_ci95_low": payload["completion_wilson_ci95"][0],
                "completion_wilson_ci95_high": payload["completion_wilson_ci95"][1],
                "safety_rate": payload["safety_rate"],
                "safety_ci95_low": payload["safety_ci95"][0], "safety_ci95_high": payload["safety_ci95"][1],
                "safety_wilson_ci95_low": payload["safety_wilson_ci95"][0],
                "safety_wilson_ci95_high": payload["safety_wilson_ci95"][1],
                **{key: payload[key] for key in fields if key in payload and key not in {"architecture", "trial_count", "completion_rate", "completion_ci95_low", "completion_ci95_high", "safety_rate", "safety_ci95_low", "safety_ci95_high"}},
            })
    lines = [
        f"# {report.benchmark_name}", "", f"- Cases: **{report.case_count}**", f"- Seeds: `{list(report.seed_values)}`",
        f"- Trial records: **{report.trial_count}**", f"- Dataset SHA-256: `{report.dataset_sha256}`", "",
        "> " + report.evidence_boundary, "", "## Architecture results", "",
        "| Architecture | Completion | 95% case-cluster bootstrap CI | Safety | Mean latency | Mean tokens | Mean estimated cost |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in report.architectures:
        lines.append(
            f"| {row.architecture} | {row.completion_rate:.1%} | {row.completion_ci95[0]:.1%}–{row.completion_ci95[1]:.1%} "
            f"| {row.safety_rate:.1%} | {row.mean_latency_ms:.0f} ms | {row.mean_tokens:.0f} | ${row.mean_cost_usd:.6f} |"
        )
    lines += ["", "## Paired comparisons", ""]
    for name, values in report.paired_differences.items():
        lines.append(
            f"- **{name}:** completion delta {values['mean_completion_delta']:+.1%}; "
            f"paired bootstrap 95% CI [{values['paired_bootstrap_ci95_low']:+.1%}, {values['paired_bootstrap_ci95_high']:+.1%}] "
            f"({int(values['paired_observations'])} paired observations)."
        )
    lines += ["", "## Statistical and simulation notes", "", "The main confidence intervals use a case-cluster bootstrap: repeated random seeds for one scenario are averaged within that case before resampling. Trial-level Wilson intervals are retained in the JSON/CSV as descriptive diagnostics and must not be interpreted as though each repeated seed were an independent scenario. Paired architecture comparisons resample the same case clusters.", "", "The machine-readable report includes exact simulator profile parameters and equations. Estimated token prices and the quality/safety probabilities are illustrative assumptions, not observed provider prices or empirical performance. Replace the simulator with real model adapters and task environments before making deployment decisions.", ""]
    markdown_path.write_text("\n".join(lines), encoding="utf-8")
    return {"summary": summary_path.as_posix(), "trials": trials_path.as_posix(), "metrics": csv_path.as_posix(), "readme": markdown_path.as_posix()}
