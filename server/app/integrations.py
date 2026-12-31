"""Integration adapters for the Package Operator demo and live deployments.

Demo mode makes no external calls. Live mode reads provider URLs and optional API keys
from environment variables; credentials are never hardcoded.
"""

import json
import os
from typing import Literal

import httpx

from .validation import contains_surrogate


Provider = Literal["crm", "calendar", "sms", "email", "e_sign", "carrier"]


def exceeds_depth(value, max_depth: int = 100) -> bool:
    """Check JSON nesting iteratively so deep provider data cannot reach serialization."""
    stack = [(value, 0)]
    while stack:
        current, depth = stack.pop()
        if depth > max_depth:
            return True
        if isinstance(current, dict):
            stack.extend((item, depth + 1) for item in current.values())
        elif isinstance(current, list):
            stack.extend((item, depth + 1) for item in current)
    return False


class IntegrationConfigurationError(RuntimeError):
    """Raised when a live provider is not configured correctly."""


class DemoIntegrationAdapter:
    """A local adapter that simulates provider synchronization."""

    def __init__(self, provider: Provider) -> None:
        self.provider = provider

    def sync(self, record_id: str) -> dict:
        return {
            "provider": self.provider,
            "status": "demo_adapter",
            "synced_records": 1,
            "payload": {"record_id": record_id, "provider": self.provider},
            "synthetic": True,
        }


class LiveIntegrationAdapter:
    """HTTP adapter for a configured live provider."""

    def __init__(self, provider: Provider, timeout: float = 10.0) -> None:
        self.provider = provider
        self.timeout = timeout

    def sync(self, record_id: str) -> dict:
        env_prefix = f"PACKAGE_OPERATOR_{self.provider.upper()}"
        url = os.getenv(f"{env_prefix}_URL")
        if not url:
            raise IntegrationConfigurationError(f"{env_prefix}_URL is required for live mode")
        api_key = os.getenv(f"{env_prefix}_API_KEY")
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    url,
                    json={"record_id": record_id, "provider": self.provider},
                    headers=headers,
                )
                response.raise_for_status()
        except (httpx.HTTPError, httpx.InvalidURL, UnicodeError) as exc:
            raise IntegrationConfigurationError(f"{self.provider} request failed") from exc
        try:
            payload = response.json()
            if exceeds_depth(payload) or contains_surrogate(payload):
                raise ValueError("Invalid provider JSON")
            json.dumps(payload, allow_nan=False)
        except (ValueError, TypeError, RecursionError, OverflowError) as exc:
            raise IntegrationConfigurationError(f"{self.provider} returned invalid JSON data") from exc
        return {
            "provider": self.provider,
            "status": "live",
            "synced_records": 1,
            "payload": payload,
            "synthetic": False,
        }


def adapter_for(provider: Provider) -> DemoIntegrationAdapter | LiveIntegrationAdapter:
    """Select live mode only when explicitly enabled by the deployer."""
    live_enabled = os.getenv("PACKAGE_OPERATOR_LIVE_INTEGRATIONS", "").lower() in {"1", "true", "yes", "on"}
    if live_enabled:
        return LiveIntegrationAdapter(provider)
    return DemoIntegrationAdapter(provider)
