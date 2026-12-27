"""Application entry point for the real local-browser CUA reference workflow."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .agent import BrowserTaskAgent
from .models import BrowserTask
from .policy import BrowserActionPolicy


class BrowserCUAApplication:
    def __init__(self, *, policy: BrowserActionPolicy | None = None, executable_path: str | None = None) -> None:
        self.policy = policy or BrowserActionPolicy()
        self.agent = BrowserTaskAgent(self.policy, executable_path=executable_path)

    def run(self, task_path: str | Path, *, fixture_root: str | Path, output_dir: str | Path) -> dict[str, Any]:
        task = BrowserTask.from_json(task_path, fixture_root=fixture_root)
        if task.max_actions > self.policy.max_action_count or len(task.actions) > self.policy.max_action_count:
            raise ValueError("task action budget exceeds configured policy")
        return self.agent.run(task, output_dir=output_dir)
