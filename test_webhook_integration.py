"""
Integration tests for webhook endpoints.

Tests. full FastAPI application with middleware.
"""

import hashlib
import hmac
import json
import os
from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient

from src.main import app


def create_signature(secret: str, payload: str) -> str:
    """Create a valid HMAC-SHA256 signature."""
    digest = hmac.new(
        secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"sha256={digest}"


@pytest.fixture
def client():
    """Create test client with environment variables set."""
    os.environ["META_API_SECRET"] = "test-secret-123"
    os.environ["META_WH_TOKEN"] = "test-verify-token"

    # Initialize app state (normally done on startup)
    app.state.META_API_SECRET = os.getenv("META_API_SECRET")
    app.state.META_WH_TOKEN = os.getenv("META_WH_TOKEN")

    with TestClient(app) as test_client:
        yield test_client


class TestHealthCheck:
    """Tests for health check endpoint."""

    def test_health_check_returns_hello(self, client):
        """Should return hello message."""
        response = client.get("/message")
        assert response.status_code == 200
        assert response.text == "Hello from FastAPI!"


class TestWebhookVerification:
    """Tests for webhook verification endpoint (GET)."""

    def test_valid_verification_request(self, client):
        """Should return challenge when verification parameters are correct."""
        response = client.get(
            "/meta/whatsapp/webhook",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "test-verify-token",
                "hub.challenge": "test123",
            },
        )
        assert response.status_code == 200
        assert response.text == "test123"

    def test_invalid_verify_token(self, client):
        """Should return 403 when verify token is wrong."""
        response = client.get(
            "/meta/whatsapp/webhook",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "wrong-token",
                "hub.challenge": "test123",
            },
        )
        assert response.status_code == 403

    def test_wrong_mode(self, client):
        """Should return 403 when mode is not 'subscribe'."""
        response = client.get(
            "/meta/whatsapp/webhook",
            params={
                "hub.mode": "invalid",
                "hub.verify_token": "test-verify-token",
                "hub.challenge": "test123",
            },
        )
        assert response.status_code == 403

    def test_missing_challenge(self, client):
        """Should return 422 when challenge is missing."""
        response = client.get(
            "/meta/whatsapp/webhook",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "test-verify-token",
            },
        )
        assert response.status_code == 422  # Validation error


class TestWebhookEvent:
    """Tests for webhook event endpoint (POST)."""

    def test_accepts_valid_webhook(self, client):
        """Should accept webhook with valid signature."""
        payload_str = '{"test": "payload"}'
        signature = create_signature("test-secret-123", payload_str)

        response = client.post(
            "/meta/whatsapp/webhook",
            content=payload_str,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Webhook received successfully"
        assert "payload" in data

    def test_rejects_missing_signature(self, client):
        """Should reject webhook without signature header."""
        response = client.post(
            "/meta/whatsapp/webhook",
            json={"test": "payload"},
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 403
        data = response.json()
        assert "error" in data

    def test_rejects_invalid_signature(self, client):
        """Should reject webhook with invalid signature."""
        response = client.post(
            "/meta/whatsapp/webhook",
            json={"test": "payload"},
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": "sha256=invalid_signature",
            },
        )
        assert response.status_code == 403
        data = response.json()
        assert data["error"] == "Invalid signature"

    def test_echoes_payload_content(self, client):
        """Should echo back to received payload."""
        payload = {"test": "data", "nested": {"key": "value"}}
        payload_str = json.dumps(payload)
        signature = create_signature("test-secret-123", payload_str)

        response = client.post(
            "/meta/whatsapp/webhook",
            content=payload_str,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["payload"] == payload

    def test_handles_text_message_payload(self, client):
        """Should handle text message webhook payload."""
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "123456789012345",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {
                                    "display_phone_number": "15551234567",
                                    "phone_number_id": "123456789012345",
                                },
                                "contacts": [
                                    {
                                        "profile": {"name": "John Doe"},
                                        "wa_id": "5511999999999",
                                    }
                                ],
                                "messages": [
                                    {
                                        "from": "5511999999999",
                                        "id": "wamid.test",
                                        "timestamp": "1698765432",
                                        "text": {"body": "Hello, this is a test message!"},
                                        "type": "text",
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }
        payload_str = json.dumps(payload)
        signature = create_signature("test-secret-123", payload_str)

        response = client.post(
            "/meta/whatsapp/webhook",
            content=payload_str,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["payload"]["object"] == "whatsapp_business_account"

    def test_handles_status_update_payload(self, client):
        """Should handle status update webhook payload."""
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "123456789012345",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {
                                    "display_phone_number": "15551234567",
                                    "phone_number_id": "123456789012345",
                                },
                                "statuses": [
                                    {
                                        "id": "wamid.test",
                                        "recipient_id": "5511999999999",
                                        "status": "delivered",
                                        "timestamp": "1698765432",
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }
        payload_str = json.dumps(payload)
        signature = create_signature("test-secret-123", payload_str)

        response = client.post(
            "/meta/whatsapp/webhook",
            content=payload_str,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": signature,
            },
        )
        assert response.status_code == 200
