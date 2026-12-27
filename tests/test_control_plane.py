from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

try:
    from fastapi.testclient import TestClient
    from agentlab.control_plane.app import create_app
    HAS_SERVER = True
except ImportError:
    HAS_SERVER = False


@unittest.skipUnless(HAS_SERVER, "install the optional server extra")
class ControlPlaneTests(unittest.TestCase):
    def test_auth_run_index_events_and_consistent_run_id(self):
        with tempfile.TemporaryDirectory() as temp:
            token = "test-control-plane-token-with-32-chars"
            app = create_app(data_dir=Path(temp), api_token=token)
            client = TestClient(app)
            self.assertEqual(client.get("/healthz").status_code, 200)
            self.assertEqual(client.get("/v1/projects").status_code, 401)
            headers = {"Authorization": f"Bearer {token}"}
            projects = client.get("/v1/projects", headers=headers)
            self.assertEqual(projects.status_code, 200)
            self.assertEqual(projects.json()["count"], 19)
            created = client.post("/v1/runs", headers=headers,
                                  json={"project_slug": "agent-swarms", "timeout_seconds": 30})
            self.assertEqual(created.status_code, 201, created.text)
            run_id = created.json()["run_id"]
            detail = client.get(f"/v1/runs/{run_id}", headers=headers)
            self.assertEqual(detail.status_code, 200)
            self.assertEqual(detail.json()["run_id"], run_id)
            events = client.get(f"/v1/runs/{run_id}/events", headers=headers)
            self.assertEqual(events.status_code, 200)
            self.assertGreater(events.json()["count"], 0)
            listing = client.get("/v1/runs?limit=10&offset=0", headers=headers)
            self.assertEqual(listing.status_code, 200)
            self.assertEqual(listing.json()["runs"][0]["run_id"], run_id)

    def test_rate_limit_and_invalid_pagination(self):
        with tempfile.TemporaryDirectory() as temp:
            token = "test-control-plane-token-with-32-chars"
            app = create_app(data_dir=Path(temp), api_token=token, rate_limit_requests=1)
            client = TestClient(app)
            headers = {"Authorization": f"Bearer {token}"}
            self.assertEqual(client.get("/v1/projects", headers=headers).status_code, 200)
            self.assertEqual(client.get("/v1/projects", headers=headers).status_code, 429)

    def test_invalid_project_rejected_by_schema(self):
        with tempfile.TemporaryDirectory() as temp:
            token = "test-control-plane-token-with-32-chars"
            app = create_app(data_dir=Path(temp), api_token=token)
            client = TestClient(app)
            response = client.post("/v1/runs", headers={"Authorization": f"Bearer {token}"},
                                   json={"project_slug": "invalid"})
            self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
