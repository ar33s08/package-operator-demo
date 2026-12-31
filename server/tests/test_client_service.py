import unittest
from datetime import date, datetime as real_datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


def future_date() -> str:
    return (date.today() + timedelta(days=30)).isoformat()


class ClientPortalTests(unittest.TestCase):
    def test_appointment_is_scheduled_with_synthetic_confirmation(self):
        response = client.post(
            "/api/portal/appointments",
            json={
                "client_id": "DEMO-CLIENT-001",
                "preferred_date": future_date(),
                "preferred_time": "10:00",
                "channel": "call",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "scheduled")
        self.assertTrue(data["appointment_id"])
        self.assertTrue(data["synthetic"])

    def test_document_upload_returns_a_synthetic_record(self):
        response = client.post(
            "/api/portal/documents",
            json={
                "client_id": "DEMO-CLIENT-001",
                "document_type": "will_trust",
                "filename": "synthetic-will.pdf",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "received")
        self.assertTrue(data["document_id"])
        self.assertTrue(data["synthetic"])

    def test_invalid_appointment_date_is_rejected(self):
        response = client.post(
            "/api/portal/appointments",
            json={
                "client_id": "DEMO-CLIENT-001",
                "preferred_date": "not-a-date",
                "preferred_time": "10:00",
                "channel": "call",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_past_appointment_is_rejected(self):
        response = client.post(
            "/api/portal/appointments",
            json={
                "client_id": "DEMO-CLIENT-001",
                "preferred_date": "2020-01-01",
                "preferred_time": "10:00",
                "channel": "call",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_timezone_aware_appointment_time_is_rejected(self):
        response = client.post(
            "/api/portal/appointments",
            json={
                "client_id": "DEMO-CLIENT-001",
                "preferred_date": future_date(),
                "preferred_time": "13:00:00+14:00",
                "channel": "call",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_lone_surrogate_string_is_rejected(self):
        response = client.post(
            "/api/portal/documents",
            content=r'{"client_id":"DEMO-CLIENT-001","document_type":"\ud800","filename":"file.pdf"}',
            headers={"content-type": "application/json"},
        )

        self.assertEqual(response.status_code, 422)

    def test_exact_current_appointment_time_is_rejected(self):
        fixed_now = real_datetime(2099, 1, 1, 10, 0)
        with patch("server.app.main.datetime") as mock_datetime:
            mock_datetime.now.return_value = fixed_now
            mock_datetime.combine.side_effect = real_datetime.combine
            response = client.post(
                "/api/portal/appointments",
                json={
                    "client_id": "DEMO-CLIENT-001",
                    "preferred_date": "2099-01-01",
                    "preferred_time": "10:00:00",
                    "channel": "call",
                },
            )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
