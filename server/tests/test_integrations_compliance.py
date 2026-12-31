import unittest

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


class IntegrationComplianceTests(unittest.TestCase):
    def test_crm_sync_uses_demo_adapter_and_creates_audit_event(self):
        response = client.post(
            "/api/integrations/crm/sync",
            json={"record_id": "DEMO-CLIENT-001"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["provider"], "crm")
        self.assertEqual(data["status"], "demo_adapter")
        self.assertGreaterEqual(data["synced_records"], 1)
        self.assertTrue(data["audit_event_id"])
        self.assertTrue(data["synthetic"])

    def test_verified_text_consent_is_cleared_with_audit_event(self):
        response = client.post(
            "/api/compliance/consent",
            json={
                "client_id": "DEMO-CLIENT-001",
                "channel": "text",
                "consent": True,
                "state": "TX",
                "license_verified": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["compliance_status"], "cleared")
        self.assertTrue(data["audit_event_id"])
        self.assertTrue(data["synthetic"])

    def test_other_demo_adapters_support_required_providers(self):
        for provider in ("calendar", "sms", "email", "e_sign", "carrier"):
            with self.subTest(provider=provider):
                response = client.post(
                    f"/api/integrations/{provider}/sync",
                    json={"record_id": "DEMO-CLIENT-001"},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["status"], "demo_adapter")

    def test_unverified_license_blocks_consent(self):
        response = client.post(
            "/api/compliance/consent",
            json={
                "client_id": "DEMO-CLIENT-001",
                "channel": "call",
                "consent": True,
                "state": "CA",
                "license_verified": False,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["compliance_status"], "blocked")

    def test_invalid_state_code_is_rejected(self):
        response = client.post(
            "/api/compliance/consent",
            json={
                "client_id": "DEMO-CLIENT-001",
                "channel": "call",
                "consent": True,
                "state": "ZZ",
                "license_verified": True,
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_audit_feed_returns_recorded_events(self):
        response = client.get("/api/compliance/audit")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("events", data)
        self.assertTrue(data["synthetic"])

    def test_unicode_state_code_is_rejected(self):
        response = client.post(
            "/api/compliance/consent",
            json={"channel": "text", "state": "mſ", "client_id": "DEMO-CLIENT-001", "consent": True, "license_verified": True},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
