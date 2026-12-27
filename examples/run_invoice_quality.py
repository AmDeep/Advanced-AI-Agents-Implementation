"""Run the end-to-end invoice-quality sample with a fresh output directory."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agentlab.pipeline import run_invoice_quality_pipeline  # noqa: E402


def main() -> int:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = ROOT / "reports" / "end_to_end" / f"run-{stamp}"
    result = run_invoice_quality_pipeline(
        ROOT / "examples/projects/invoice-quality/input/invoices.csv",
        ROOT / "examples/projects/invoice-quality/specs/brief.json",
        output,
    )
    print(json.dumps({"status": result["status"], "run_id": result["run_id"], "output_dir": str(output), "results": result["results"], "acceptance": result["acceptance"]}, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
