import unittest

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


class ReceptionistTests(unittest.TestCase):
    def test_receptionist_intake_creates_structured_record(self):
        response = client.post(
            "/api/receptionist/intake",
            json={
                "channel": "call",
                "message": "Synthetic caller wants a life insurance review",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "structured")
        self.assertTrue(data["record_id"])
        self.assertTrue(data["synthetic"])


if __name__ == "__main__":
    unittest.main()
