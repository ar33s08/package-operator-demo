import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from server.app.integrations import DemoIntegrationAdapter, LiveIntegrationAdapter, adapter_for
from server.app.main import app


client = TestClient(app)


class FakeResponse:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error

    def raise_for_status(self):
        return None

    def json(self):
        if self.error is not None:
            raise self.error
        return self.payload


class FakeClient:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def post(self, *args, **kwargs):
        return FakeResponse(self.payload, self.error)


def live_environment(url="https://example.com"):
    return {
        "PACKAGE_OPERATOR_LIVE_INTEGRATIONS": "true",
        "PACKAGE_OPERATOR_CRM_URL": url,
    }


class IntegrationFactoryTests(unittest.TestCase):
    def test_factory_defaults_to_demo_adapter(self):
        with patch.dict(os.environ, {}, clear=True):
            adapter = adapter_for("crm")

        self.assertIsInstance(adapter, DemoIntegrationAdapter)

    def test_factory_selects_live_adapter_when_enabled(self):
        with patch.dict(os.environ, {"PACKAGE_OPERATOR_LIVE_INTEGRATIONS": "true"}, clear=True):
            adapter = adapter_for("crm")

        self.assertIsInstance(adapter, LiveIntegrationAdapter)

    def test_live_mode_missing_configuration_returns_503(self):
        with patch.dict(os.environ, {"PACKAGE_OPERATOR_LIVE_INTEGRATIONS": "true"}, clear=True):
            response = client.post("/api/integrations/crm/sync", json={"record_id": "DEMO-CLIENT-001"})

        self.assertEqual(response.status_code, 503)

    def test_malformed_live_url_returns_503(self):
        with patch.dict(
            os.environ,
            {
                "PACKAGE_OPERATOR_LIVE_INTEGRATIONS": "true",
                "PACKAGE_OPERATOR_CRM_URL": "http://example.com:bad",
            },
            clear=True,
        ):
            response = client.post("/api/integrations/crm/sync", json={"record_id": "DEMO-CLIENT-001"})

        self.assertEqual(response.status_code, 503)

    def test_non_finite_upstream_json_returns_503(self):
        for value in (float("nan"), float("inf"), float("-inf"), 1e309):
            with self.subTest(value=value):
                with (
                    patch.dict(os.environ, live_environment(), clear=True),
                    patch("server.app.integrations.httpx.Client", return_value=FakeClient({"value": value})),
                ):
                    response = client.post("/api/integrations/crm/sync", json={"record_id": "DEMO-CLIENT-001"})
                self.assertEqual(response.status_code, 503)

    def test_live_sync_marks_audit_event_non_synthetic(self):
        with (
            patch.dict(os.environ, live_environment(), clear=True),
            patch("server.app.integrations.httpx.Client", return_value=FakeClient({"ok": True})),
            patch("server.app.main.AUDIT_EVENTS", []),
        ):
            response = client.post("/api/integrations/crm/sync", json={"record_id": "DEMO-CLIENT-001"})
            event_id = response.json()["audit_event_id"]
            audit = client.get("/api/compliance/audit").json()

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["synthetic"])
        self.assertFalse(audit["synthetic"])
        event = next(item for item in audit["events"] if item["event_id"] == event_id)
        self.assertFalse(event["synthetic"])

    def test_malformed_upstream_json_returns_503(self):
        with (
            patch.dict(os.environ, live_environment(), clear=True),
            patch("server.app.integrations.httpx.Client", return_value=FakeClient(error=ValueError("bad json"))),
        ):
            response = client.post("/api/integrations/crm/sync", json={"record_id": "DEMO-CLIENT-001"})

        self.assertEqual(response.status_code, 503)

    def test_deeply_nested_upstream_json_returns_503(self):
        payload = {}
        current = payload
        for _ in range(2000):
            current["next"] = {}
            current = current["next"]
        with (
            patch.dict(os.environ, live_environment(), clear=True),
            patch("server.app.integrations.httpx.Client", return_value=FakeClient(payload)),
        ):
            response = client.post("/api/integrations/crm/sync", json={"record_id": "DEMO-CLIENT-001"})

        self.assertEqual(response.status_code, 503)

    def test_unicode_url_returns_503(self):
        def fake_getenv(key, default=None):
            if key == "PACKAGE_OPERATOR_LIVE_INTEGRATIONS":
                return "true"
            if key == "PACKAGE_OPERATOR_CRM_URL":
                return "http://example.com/\ud800"
            return default

        with patch("server.app.integrations.os.getenv", side_effect=fake_getenv):
            response = client.post("/api/integrations/crm/sync", json={"record_id": "DEMO-CLIENT-001"})

        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
