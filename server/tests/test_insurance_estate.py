import unittest

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


class InsuranceNeedsTests(unittest.TestCase):
    def test_life_needs_assessment_returns_coverage_gap_and_follow_up(self):
        response = client.post(
            "/api/insurance/needs",
            json={
                "product_line": "life",
                "annual_income": 120000,
                "dependents": 2,
                "existing_coverage": 100000,
                "goals": ["income replacement", "final expenses"],
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["product_line"], "life")
        self.assertGreater(data["estimated_need"], 0)
        self.assertGreater(data["coverage_gap"], 0)
        self.assertTrue(data["follow_up_task"]["created"])
        self.assertTrue(data["synthetic"])
    def test_estate_checklist_reports_missing_items_and_referral(self):
        response = client.post(
            "/api/estate/checklist",
            json={
                "items": {
                    "will_trust": True,
                    "power_of_attorney": False,
                    "healthcare_directive": False,
                    "beneficiary_review": True,
                    "estate_liquidity": False,
                }
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreater(data["percent_complete"], 0)
        self.assertLess(data["percent_complete"], 100)
        self.assertIn("power_of_attorney", data["missing_items"])
        self.assertTrue(data["referral_task"]["created"])

    def test_non_finite_numeric_input_is_rejected(self):
        response = client.post(
            "/api/insurance/needs",
            content='{"product_line":"life","annual_income":1e309,"dependents":1,"existing_coverage":0,"goals":[]}',
            headers={"content-type": "application/json"},
        )

        self.assertEqual(response.status_code, 422)

    def test_overflowing_numeric_result_is_rejected(self):
        response = client.post(
            "/api/insurance/needs",
            json={
                "product_line": "life",
                "annual_income": 1.7e308,
                "dependents": 1,
                "existing_coverage": 0,
                "goals": [],
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_oversized_dependents_are_rejected(self):
        response = client.post(
            "/api/insurance/needs",
            json={
                "product_line": "life",
                "annual_income": 100000,
                "dependents": 10**400,
                "existing_coverage": 0,
                "goals": [],
            },
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
