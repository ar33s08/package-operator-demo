import unittest

from fastapi.testclient import TestClient

from server.app.main import app


client = TestClient(app)


class PortalESignTests(unittest.TestCase):
    def test_esignature_is_recorded_as_synthetic(self):
        response = client.post(
            "/api/portal/esign",
            json={"document_type": "needs_summary", "signer_name": "Demo Client"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "signed")
        self.assertTrue(data["signature_id"])
        self.assertTrue(data["synthetic"])


if __name__ == "__main__":
    unittest.main()
