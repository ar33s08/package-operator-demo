import unittest

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


class EducationTests(unittest.TestCase):
    def test_education_endpoint_returns_resources_and_calculators(self):
        response = client.get("/api/education")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["resources"])
        self.assertTrue(data["calculators"])
        self.assertTrue(data["synthetic"])

    def test_analytics_endpoint_returns_product_and_service_metrics(self):
        response = client.get("/api/analytics")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["product_lines"])
        self.assertIn("follow_up_aging", data)
        self.assertIn("estate_document_completion", data)
        self.assertTrue(data["synthetic"])

    def test_retirement_calculator_returns_income_gap(self):
        response = client.post(
            "/api/education/retirement",
            json={"annual_expenses": 80000, "guaranteed_income": 30000, "desired_income": 100000},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["expense_coverage_percent"], 38)
        self.assertEqual(data["income_gap"], 70000)
        self.assertTrue(data["synthetic"])

    def test_analytics_reflects_new_demo_records(self):
        before = client.get("/api/analytics").json().get("record_counts", {}).get("needs_assessments", 0)
        client.post(
            "/api/insurance/needs",
            json={
                "product_line": "life",
                "annual_income": 90000,
                "dependents": 1,
                "existing_coverage": 50000,
                "goals": [],
            },
        )
        data = client.get("/api/analytics").json()
        counts = data.get("record_counts", {})

        self.assertIn("record_counts", data)
        self.assertGreater(counts.get("needs_assessments", 0), before)
        self.assertIn("service_records", counts)
        self.assertTrue(data["synthetic"])

    def test_retirement_overflow_is_rejected(self):
        response = client.post(
            "/api/education/retirement",
            json={"annual_expenses": 1, "guaranteed_income": 1e308, "desired_income": 0},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
