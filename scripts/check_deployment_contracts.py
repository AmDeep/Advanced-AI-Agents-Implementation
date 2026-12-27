"""Validate the local container deployment's explicit security posture."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    compose_path = ROOT / "deploy/docker-compose.yml"
    dockerfile_path = ROOT / "Dockerfile.server"
    compose = compose_path.read_text(encoding="utf-8")
    dockerfile = dockerfile_path.read_text(encoding="utf-8")
    requirements = {
        "loopback_only_host_binding": '"127.0.0.1:8765:8765"' in compose,
        "required_external_token": "${AGENTLAB_CONTROL_TOKEN:?" in compose,
        "read_only_root_filesystem": "read_only: true" in compose,
        "capabilities_dropped": "cap_drop:" in compose and "- ALL" in compose,
        "no_new_privileges": "no-new-privileges:true" in compose,
        "persistent_data_volume": "agentlab-data:/var/lib/agentlab" in compose,
        "healthcheck_configured": "healthcheck:" in compose and "/healthz" in compose,
        "non_root_container_user": "USER 10001:10001" in dockerfile,
        "server_extra_installed": "'.[server]'" in dockerfile,
        "documented_exposure_boundary": (ROOT / "docs/operations/container-deployment.md").is_file(),
    }
    payload = {
        "checks": requirements,
        "passed": all(requirements.values()),
        "evidence_boundary": "static deployment configuration contract; Docker image build and runtime were not executed by this checker",
    }
    print(json.dumps(payload, indent=2))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
