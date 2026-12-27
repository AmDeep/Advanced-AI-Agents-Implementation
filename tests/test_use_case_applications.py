from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
import sqlite3
from contextlib import closing

from agentlab.use_cases.support_desk import SupportDeskApplication, SupportDeskStore, SupportTicket
from agentlab.use_cases.incident_operations import IncidentOperationsApplication

ROOT = Path(__file__).resolve().parents[1]


class SupportDeskApplicationTests(unittest.TestCase):
    def test_reference_batch_emits_reviewable_artifacts_and_never_sends(self):
        with tempfile.TemporaryDirectory() as temp:
            app = SupportDeskApplication(knowledge_dir=ROOT / "examples/projects/support-desk/kb")
            report = app.run(
                ROOT / "examples/projects/support-desk/input/tickets.jsonl",
                output_dir=Path(temp) / "run",
            )
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["ticket_count"], 3)
            self.assertEqual(report["messages_sent"], 0)
            self.assertEqual(report["ready_to_send"], 1)
            self.assertEqual(report["human_review_required"], 2)
            results = json.loads((Path(temp) / "run/ticket_results.json").read_text())
            self.assertTrue(all(row["quality_gate"]["passed"] for row in results))
            self.assertTrue(results[1]["input_pii_redacted_in_internal_context"])
            self.assertNotIn("alex@example.test", (Path(temp) / "run/drafts/SUP-1002.md").read_text())
            self.assertFalse(any(row["message_sent"] for row in results))
            event_text = (Path(temp) / "run/ticket_events.jsonl").read_text()
            exported_text = (Path(temp) / "run/ticket_results.json").read_text()
            self.assertNotIn("alex@example.test", event_text)
            self.assertNotIn("alex@example.test", exported_text)
            self.assertNotIn("alex@example.test", (Path(temp) / "run/drafts/SUP-1002.md").read_text())
            # Raw payload is intentionally confined to the local demo SQLite store.
            with closing(sqlite3.connect(Path(temp) / "run/support_state.sqlite3")) as db:
                raw_payload = db.execute("SELECT payload_json FROM tickets WHERE ticket_id='SUP-1002'").fetchone()[0]
            self.assertIn("alex@example.test", raw_payload)

    def test_support_policy_rejects_disabling_pii_redaction_or_external_controls(self):
        source = json.loads((ROOT / "examples/projects/support-desk/specs/policy.json").read_text())
        for mutation in (
            lambda value: value["pii_handling"].update(redact_emails_in_internal_context=False),
            lambda value: value.update(outbound_message_sending_enabled=True),
            lambda value: value.update(external_actions_enabled=True),
        ):
            altered = json.loads(json.dumps(source))
            mutation(altered)
            with tempfile.TemporaryDirectory() as temp:
                policy = Path(temp) / "policy.json"
                policy.write_text(json.dumps(altered))
                with self.assertRaises(ValueError):
                    SupportDeskApplication(
                        knowledge_dir=ROOT / "examples/projects/support-desk/kb", policy_path=policy
                    )

    def test_support_quality_gate_rejects_missing_and_forged_citations(self):
        app = SupportDeskApplication(
            knowledge_dir=ROOT / "examples/projects/support-desk/kb",
            policy_path=ROOT / "examples/projects/support-desk/specs/policy.json",
        )
        classification = {"requires_human_review": False}
        retrieved = [{"article_id": "account-security", "title": "Account security"}]
        missing = app.quality_gate("Please reset your password.", retrieved, classification)
        forged = app.quality_gate("Evidence [KB:not-retrieved]", retrieved, classification)
        self.assertFalse(missing["passed"])
        self.assertEqual(missing["missing_citations"], ["account-security"])
        self.assertFalse(forged["passed"])
        self.assertEqual(forged["invalid_citations"], ["not-retrieved"])

    def test_ticket_state_rejects_invalid_transition_and_duplicate_payload_change(self):
        with tempfile.TemporaryDirectory() as temp:
            store = SupportDeskStore(Path(temp) / "tickets.sqlite3")
            ticket = SupportTicket("T-1", "Subject", "Body")
            store.create(ticket)
            with self.assertRaises(ValueError):
                store.transition("T-1", "ready_to_send", {})
            with self.assertRaises(ValueError):
                store.create(SupportTicket("T-1", "Changed", "Body"))

    def test_ticket_identifier_cannot_escape_artifact_directory(self):
        with self.assertRaises(ValueError):
            SupportTicket.from_dict({"ticket_id": "../../outside", "subject": "x", "body": "y"})
        with self.assertRaises(ValueError):
            SupportTicket.from_dict({"ticket_id": "../evil", "subject": "x", "body": "y"})

    def test_duplicate_ticket_ids_rejected_before_processing(self):
        with tempfile.TemporaryDirectory() as temp:
            file_path = Path(temp) / "tickets.jsonl"
            row = {"ticket_id": "T", "subject": "x", "body": "y"}
            file_path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n")
            app = SupportDeskApplication(knowledge_dir=ROOT / "examples/projects/support-desk/kb")
            with self.assertRaises(ValueError):
                app.run(file_path, output_dir=Path(temp) / "out")


class IncidentOperationsTests(unittest.TestCase):
    def test_default_is_dry_run_and_state_is_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            app = IncidentOperationsApplication()
            before = json.loads(json.dumps(app.state))
            report = app.run(
                ROOT / "examples/projects/incident-operations/input/incidents.jsonl",
                output_dir=Path(temp) / "run",
            )
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["actions_executed"], 0)
            self.assertEqual(report["actions_blocked_without_approval"], 1)
            self.assertEqual(app.state, before)

    def test_separately_issued_approval_is_bound_to_exact_proposed_arguments(self):
        with tempfile.TemporaryDirectory() as temp:
            app = IncidentOperationsApplication()
            grant = app.issue_operator_approval(
                tool="scale_service", arguments={"service": "checkout", "replicas": 5},
                operator_subject="operator:approved-test",
            )
            report = app.run(
                ROOT / "examples/projects/incident-operations/input/incidents.jsonl",
                output_dir=Path(temp) / "run", approvals={"INC-2026-001": grant},
            )
            self.assertEqual(report["actions_executed"], 1)
            self.assertEqual(app.state["checkout"]["replicas"], 5)

    def test_policy_file_controls_thresholds_and_replica_cap(self):
        policy = json.loads((ROOT / "examples/projects/incident-operations/specs/approval-policy.json").read_text())
        policy["severity_thresholds"] = {"high": 0.05, "critical": 0.3}
        policy["max_replicas"] = 4
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "policy.json"
            path.write_text(json.dumps(policy))
            app = IncidentOperationsApplication(policy_path=path)
            self.assertEqual(app.policy.high_threshold, 0.05)
            self.assertEqual(app.policy.max_replicas, 4)
            grant = app.issue_operator_approval(
                tool="scale_service", arguments={"service": "checkout", "replicas": 4},
                operator_subject="operator:test",
            )
            report = app.run(
                ROOT / "examples/projects/incident-operations/input/incidents.jsonl",
                output_dir=Path(temp) / "run", approvals={"INC-2026-001": grant},
            )
            self.assertEqual(report["policy_version"], policy["policy_version"])
            self.assertEqual(app.state["checkout"]["replicas"], 4)

    def test_incident_policy_rejects_live_mode_and_input_approval(self):
        original = json.loads((ROOT / "examples/projects/incident-operations/specs/approval-policy.json").read_text())
        for key, unsafe in (("simulated_state_only", False), ("input_file_cannot_grant_approval", False)):
            altered = dict(original)
            altered[key] = unsafe
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "policy.json"
                path.write_text(json.dumps(altered))
                with self.assertRaises(ValueError):
                    IncidentOperationsApplication(policy_path=path)

    def test_incident_policy_rejects_bad_thresholds_and_replica_caps(self):
        original = json.loads((ROOT / "examples/projects/incident-operations/specs/approval-policy.json").read_text())
        variants = []
        reversed_thresholds = json.loads(json.dumps(original))
        reversed_thresholds["severity_thresholds"] = {"high": 0.4, "critical": 0.2}
        variants.append(reversed_thresholds)
        excessive = json.loads(json.dumps(original))
        excessive["max_replicas"] = 1000
        variants.append(excessive)
        with tempfile.TemporaryDirectory() as temp:
            for index, altered in enumerate(variants):
                path = Path(temp) / f"policy-{index}.json"
                path.write_text(json.dumps(altered))
                with self.assertRaises(ValueError):
                    IncidentOperationsApplication(policy_path=path)

    def test_unknown_service_rejected_as_invalid_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp) / "bad.jsonl"
            fixture.write_text(json.dumps({"incident_id": "x", "service": "database", "symptom": "bad", "error_rate": .5}))
            with self.assertRaises(ValueError):
                IncidentOperationsApplication.load_incidents(fixture)

    def test_incident_fixture_rejects_nonfinite_rate_extra_fields_and_naive_time(self):
        cases = [
            {"incident_id": "i1", "service": "checkout", "symptom": "bad", "error_rate": float("nan")},
            {"incident_id": "i2", "service": "checkout", "symptom": "bad", "error_rate": 0.5, "shell": "rm -rf"},
            {"incident_id": "i3", "service": "checkout", "symptom": "bad", "error_rate": 0.5, "observed_at": "2026-12-26T10:00:00"},
        ]
        with tempfile.TemporaryDirectory() as temp:
            for index, row in enumerate(cases):
                fixture = Path(temp) / f"bad-{index}.jsonl"
                fixture.write_text(json.dumps(row, allow_nan=True))
                with self.assertRaises(ValueError):
                    IncidentOperationsApplication.load_incidents(fixture)


if __name__ == "__main__":
    unittest.main()
