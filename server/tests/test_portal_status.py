import unittest
from datetime import date, timedelta

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


class PortalStatusTests(unittest.TestCase):
    def test_status_reflects_synthetic_portal_records(self):
        client_id = "STATUS-CLIENT-001"
        client.post(
            "/api/portal/appointments",
            json={"client_id": client_id, "preferred_date": (date.today() + timedelta(days=30)).isoformat(), "preferred_time": "10:00", "channel": "call"},
        )
        client.post(
            "/api/portal/documents",
            json={"client_id": client_id, "document_type": "will_trust", "filename": "synthetic-will.pdf"},
        )
        client.post(
            "/api/portal/esign",
            json={"client_id": client_id, "document_type": "needs_summary", "signer_name": "Demo Client"},
        )

        response = client.get("/api/portal/status", params={"client_id": client_id})

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreaterEqual(data["documents_received"], 1)
        self.assertGreaterEqual(data["appointments_scheduled"], 1)
        self.assertGreaterEqual(data["esignatures_recorded"], 1)
        self.assertEqual(data["policy_status"], "active")
        self.assertTrue(data["synthetic"])


if __name__ == "__main__":
    unittest.main()
