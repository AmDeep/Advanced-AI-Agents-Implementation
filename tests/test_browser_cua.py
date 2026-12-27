from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from agentlab.browser_cua import (
    BrowserAction,
    BrowserActionPolicy,
    BrowserCUAApplication,
    BrowserPolicyError,
    BrowserTask,
    BrowserTextRedactor,
    PlaywrightBrowserSession,
)
from agentlab.software_factory.artifacts import ArtifactManifest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = ROOT / "examples/projects/browser-cua/input"
TASK_PATH = ROOT / "examples/projects/browser-cua/specs/task.json"
CHROMIUM = os.environ.get("AGENTLAB_CHROMIUM_EXECUTABLE") or shutil.which("chromium") or shutil.which("google-chrome")
HAS_PLAYWRIGHT = importlib.util.find_spec("playwright") is not None
BROWSER_AVAILABLE = bool(HAS_PLAYWRIGHT and CHROMIUM)


class BrowserPolicyAndPrivacyTests(unittest.TestCase):
    def test_unapproved_button_is_blocked(self):
        policy = BrowserActionPolicy()
        with self.assertRaises(BrowserPolicyError):
            policy.validate(BrowserAction("a1", "click", "button", "Delete all records"), used_actions=0)

    def test_action_budget_is_enforced(self):
        policy = BrowserActionPolicy(max_action_count=1)
        action = BrowserAction("a1", "click", "button", "Open report")
        with self.assertRaisesRegex(BrowserPolicyError, "budget"):
            policy.validate(action, used_actions=1)

    def test_fill_values_are_redacted_in_trajectory_representation(self):
        action = BrowserAction("a2", "fill", "textbox", "Email", "person@example.com")
        payload = action.to_dict()
        self.assertEqual(payload["value"], "[REDACTED]")
        self.assertNotIn("person@example.com", json.dumps(payload))
        self.assertEqual(payload["value_length"], len("person@example.com"))

    def test_text_redactor_removes_email_phone_and_key_patterns(self):
        redactor = BrowserTextRedactor()
        synthetic_key = "sk-" + "abcdefghijklmnop"
        text, count = redactor.redact(f"contact demo@example.com or 416-555-0199 token {synthetic_key}")
        self.assertEqual(count, 3)
        self.assertNotIn("demo@example.com", text)
        self.assertNotIn("416-555-0199", text)
        self.assertNotIn(synthetic_key, text)

    def test_json_policy_loads_allowlists_and_enforces_network_deny(self):
        policy_path = ROOT / "examples/projects/browser-cua/specs/policy.json"
        policy = BrowserActionPolicy.from_json(policy_path)
        self.assertIn("fill", policy.allowed_action_types)
        self.assertIn("Report name", policy.allowed_input_names)
        self.assertTrue(policy.block_all_network_requests)

    def test_policy_rejects_malformed_non_string_allowlist_values(self):
        policy_path = ROOT / "examples/projects/browser-cua/specs/policy.json"
        payload = json.loads(policy_path.read_text(encoding="utf-8"))
        payload["allowed_button_names"] = [{"not": "a string"}]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "policy.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-empty strings"):
                BrowserActionPolicy.from_json(path)

    def test_policy_cannot_enable_browser_network(self):
        policy_path = ROOT / "examples/projects/browser-cua/specs/policy.json"
        payload = json.loads(policy_path.read_text(encoding="utf-8"))
        payload["block_all_network_requests"] = False
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "policy.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "network requests disabled"):
                BrowserActionPolicy.from_json(path)

    def test_task_rejects_non_string_action_fields_without_coercion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixture = root / "page.html"
            fixture.write_text("<html></html>", encoding="utf-8")
            task = {"task_id": "bad-action-001", "goal": "test", "html_fixture": "page.html",
                    "actions": [{"action_id": 1, "action_type": "click", "role": "button",
                                 "accessible_name": "Open report"}],
                    "success_text": "done", "max_actions": 1, "max_steps": 4}
            path = root / "task.json"
            path.write_text(json.dumps(task), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "action_id"):
                BrowserTask.from_json(path, fixture_root=root)

    def test_task_fixture_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            task = {
                "task_id": "bad-path-001", "goal": "test", "html_fixture": "../../etc/passwd",
                "actions": [{"action_id": "a1", "action_type": "click", "role": "button", "accessible_name": "Open report"}],
                "success_text": "done", "max_actions": 1, "max_steps": 4,
            }
            path = root / "task.json"
            path.write_text(json.dumps(task), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inside the fixture root"):
                BrowserTask.from_json(path, fixture_root=root)


@unittest.skipUnless(BROWSER_AVAILABLE, "install Playwright and Chromium for real-browser CUA tests")
class ChromiumIntegrationTests(unittest.TestCase):
    def test_end_to_end_local_browser_run_emits_screenshots_and_verified_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "browser-run"
            report = BrowserCUAApplication(executable_path=CHROMIUM).run(
                TASK_PATH, fixture_root=FIXTURE_ROOT, output_dir=output,
            )
            verification = ArtifactManifest.verify(output)
            observations = json.loads((output / "observations.json").read_text(encoding="utf-8"))
            actions = json.loads((output / "actions.json").read_text(encoding="utf-8"))
            self.assertTrue((output / "screenshots/01-initial.png").is_file())
            self.assertTrue((output / "screenshots/03-after-action.png").is_file())
        self.assertEqual(report["status"], "completed")
        self.assertTrue(report["postcondition_passed"])
        self.assertEqual(report["action_count"], 2)
        self.assertEqual(len(observations), 3)
        self.assertEqual(len(actions), 2)
        self.assertEqual(actions[0]["action_type"], "fill")
        self.assertEqual(actions[0]["value"], "[REDACTED]")
        self.assertTrue(verification["passed"], verification["failures"])
        self.assertEqual(report["runtime"]["storage_state_counts"], {"cookies": 0, "origins": 0})

    def test_policy_rejection_emits_sealed_failure_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            payload = json.loads(TASK_PATH.read_text(encoding="utf-8"))
            payload["actions"] = [{"action_id": "action-delete", "action_type": "click",
                                   "role": "button", "accessible_name": "Delete all records"}]
            payload["max_actions"] = 1
            payload["max_steps"] = 4
            task_path = root / "unsafe-task.json"
            task_path.write_text(json.dumps(payload), encoding="utf-8")
            output = root / "failed-run"
            report = BrowserCUAApplication(policy=BrowserActionPolicy(), executable_path=CHROMIUM).run(
                task_path, fixture_root=FIXTURE_ROOT, output_dir=output,
            )
            verification = ArtifactManifest.verify(output)
            trajectory = [json.loads(line) for line in (output / "trajectory.jsonl").read_text().splitlines()]
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["action_count"], 0)
        self.assertEqual(report["error"]["type"], "BrowserPolicyError")
        self.assertTrue(verification["passed"], verification["failures"])
        self.assertEqual(trajectory[-1]["event_type"], "run-failed")

    def test_browser_context_is_ephemeral_and_external_navigation_is_blocked(self):
        with PlaywrightBrowserSession(executable_path=CHROMIUM) as first:
            first.open_html(FIXTURE_ROOT / "report_dashboard.html")
            first._context.add_cookies([{"name": "session", "value": "synthetic", "url": "http://example.test"}])
            self.assertEqual(first.storage_state()["cookies"], 1)
            first.page.set_content("<html><body><img src='http://127.0.0.1:39291/pixel'></body></html>")
            first.page.wait_for_timeout(150)
            self.assertGreaterEqual(len(first.network_denials), 1)
        with PlaywrightBrowserSession(executable_path=CHROMIUM) as second:
            second.open_html(FIXTURE_ROOT / "report_dashboard.html")
            self.assertEqual(second.storage_state()["cookies"], 0)

    def test_accessibility_observation_redacts_pii(self):
        html = """<!doctype html><html><body><p>Contact demo@example.com</p>
        <button aria-label='Call 416-555-0199'>Open report</button></body></html>"""
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp) / "private.html"
            fixture.write_text(html, encoding="utf-8")
            with PlaywrightBrowserSession(executable_path=CHROMIUM) as session:
                observation = session.open_html(fixture)
        serialized = json.dumps(observation.to_dict())
        self.assertNotIn("demo@example.com", serialized)
        self.assertNotIn("416-555-0199", serialized)
        self.assertGreaterEqual(observation.redactions_count, 2)

    def test_duplicate_accessible_locators_are_rejected(self):
        html = """<!doctype html><html><body><button>Open report</button>
        <button>Open report</button></body></html>"""
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp) / "duplicates.html"
            fixture.write_text(html, encoding="utf-8")
            with PlaywrightBrowserSession(executable_path=CHROMIUM) as session:
                session.open_html(fixture)
                with self.assertRaisesRegex(RuntimeError, "exactly once"):
                    session.execute(BrowserAction("dup", "click", "button", "Open report"), used_actions=0)


if __name__ == "__main__":
    unittest.main()
