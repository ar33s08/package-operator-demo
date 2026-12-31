import unittest

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


class OngoingServiceTests(unittest.TestCase):
    def test_annual_policy_review_is_scheduled(self):
        response = client.post(
            "/api/service/reviews",
            json={"policy_id": "SYN-POLICY-001", "review_type": "annual"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "scheduled")
        self.assertTrue(data["review_id"])
        self.assertTrue(data["next_review_date"])
        self.assertTrue(data["synthetic"])

    def test_claims_intake_records_synthetic_claim(self):
        response = client.post(
            "/api/service/claims",
            json={"policy_id": "SYN-POLICY-001", "claim_type": "death_benefit"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "intake_recorded")
        self.assertTrue(data["claim_id"])
        self.assertTrue(data["next_review_date"])
        self.assertTrue(data["synthetic"])


if __name__ == "__main__":
    unittest.main()
