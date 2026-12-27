#!/usr/bin/env python3
"""Run successful and rejected-action Playwright reference scenarios."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--success-dir", type=Path, default=ROOT / "reports/use-cases/browser-cua/v0.12.0-reference")
    parser.add_argument("--rejection-dir", type=Path, default=ROOT / "reports/use-cases/browser-cua/policy-rejection-v0.12.0")
    parser.add_argument("--executable", default=None)
    parser.add_argument("--replace", action="store_true", help="replace only the two explicitly selected output directories")
    args = parser.parse_args()
    success_dir = args.success_dir.resolve()
    rejection_dir = args.rejection_dir.resolve()
    for output in (success_dir, rejection_dir):
        if output.exists():
            if not args.replace:
                raise SystemExit(f"output exists (pass --replace to rebuild): {output}")
            shutil.rmtree(output)
    from agentlab.browser_cua import BrowserActionPolicy, BrowserCUAApplication
    policy = BrowserActionPolicy.from_json(ROOT / "examples/projects/browser-cua/specs/policy.json")
    app = BrowserCUAApplication(policy=policy, executable_path=args.executable)
    success = app.run(ROOT / "examples/projects/browser-cua/specs/task.json",
                      fixture_root=ROOT / "examples/projects/browser-cua/input", output_dir=success_dir)
    rejection = app.run(ROOT / "examples/projects/browser-cua/specs/policy-rejection-task.json",
                        fixture_root=ROOT / "examples/projects/browser-cua/input", output_dir=rejection_dir)
    summary = {
        "status": "passed" if success.get("status") == "completed" and rejection.get("status") == "failed"
                  and rejection.get("action_count") == 0 else "failed",
        "success": {"status": success.get("status"), "actions": success.get("action_count"),
                    "observations": success.get("observation_count"), "artifacts": success.get("artifact_count")},
        "policy_rejection": {"status": rejection.get("status"), "error": rejection.get("error"),
                             "actions": rejection.get("action_count"), "artifacts": rejection.get("artifact_count")},
        "evidence_boundary": "Playwright Chromium against local HTML fixture; external requests denied; not OS-level isolation.",
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
