"""Static presence checks for the checked-in TLA+ teaching models (not a TLC run)."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = [
    {
        "model": ROOT / "formal/AgentQueue.tla",
        "config": ROOT / "formal/AgentQueue.cfg",
        "definitions": (
            "Init ==", "Claim(m, w) ==", "Acknowledge(m, w) ==", "Fail(m, w) ==",
            "Next ==", "Spec ==", "TypeOK ==", "TerminalHasNoOwner ==",
            "LeaseHasExactlyOneOwner ==", "AttemptsNeverExceedBound ==",
        ),
        "config_terms": (
            "SPECIFICATION Spec", "Workers =", "Messages =", "MaxAttempts =",
            "TypeOK", "TerminalHasNoOwner", "LeaseHasExactlyOneOwner", "AttemptsNeverExceedBound",
        ),
    },
    {
        "model": ROOT / "formal/AgentTaskLifecycle.tla",
        "config": ROOT / "formal/AgentTaskLifecycle.cfg",
        "definitions": (
            "Init ==", "Start ==", "RequestInput ==", "RequestAuth ==", "Resume ==",
            "AttachArtifact ==", "Complete ==", "Fail ==", "Cancel ==", "Reject ==",
            "Next ==", "Spec ==", "TypeOK ==", "ArtifactsHaveBound ==", "RevisionCoversArtifacts ==",
        ),
        "config_terms": (
            "SPECIFICATION Spec", "MaxArtifacts =", "TypeOK", "ArtifactsHaveBound", "RevisionCoversArtifacts",
        ),
    },
]


def main() -> int:
    issues: list[str] = []
    checked: list[dict[str, str]] = []
    for item in MODELS:
        model_path = item["model"]
        config_path = item["config"]
        if not model_path.is_file() or not config_path.is_file():
            issues.append(f"formal model or TLC configuration is missing: {model_path.name}")
            continue
        model = model_path.read_text(encoding="utf-8")
        config = config_path.read_text(encoding="utf-8")
        for required in item["definitions"]:
            if required not in model:
                issues.append(f"{model_path.name} missing required definition: {required}")
        for required in item["config_terms"]:
            if required not in config:
                issues.append(f"{config_path.name} missing required declaration: {required}")
        if not model.rstrip().endswith("===="):
            issues.append(f"{model_path.name} missing TLA+ module terminator '===='")
        checked.append({"model": str(model_path.relative_to(ROOT)), "config": str(config_path.relative_to(ROOT))})
    print(json.dumps({
        "models_checked": checked,
        "passed": not issues,
        "issues": issues,
        "evidence_boundary": "static artifact contract only; TLC/model-checker execution is not implied",
    }, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
