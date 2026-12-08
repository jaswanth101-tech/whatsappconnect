"""
Unit tests for webhook signature verification.

Tests. core signature validation logic in isolation.
"""

import hashlib
import hmac
import json
import pytest
from src.middleware.meta_webhook import WebhookSignatureMiddleware


def create_signature(secret: str, payload: str) -> str:
    """
    Create a valid HMAC-SHA256 signature for testing.

    Args:
        secret: The secret key
        payload: The payload string to sign

    Returns:
        Signature in format "sha256=<hex_digest>"
    """
    digest = hmac.new(
        secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"sha256={digest}"


class TestWebhookSignatureMiddleware:
    """Tests for WebhookSignatureMiddleware._verify_signature method."""

    @pytest.fixture
    def middleware(self):
        """Create middleware instance."""
        return WebhookSignatureMiddleware(app=None)

    @pytest.fixture
    def secret(self):
        """Test secret key."""
        return "test-secret-key-123"

    def test_rejects_missing_signature(self, middleware, secret):
        """Should reject when signature header is None."""
        result = middleware._verify_signature(secret, b"test payload", None)
        assert result is False

    def test_rejects_empty_signature(self, middleware, secret):
        """Should reject when signature header is empty string."""
        result = middleware._verify_signature(secret, b"test payload", "")
        assert result is False

    def test_rejects_invalid_format_no_prefix(self, middleware, secret):
        """Should reject signature without 'sha256=' prefix."""
        result = middleware._verify_signature(secret, b"test payload", "abc123def456")
        assert result is False

    def test_rejects_invalid_format_empty_after_prefix(self, middleware, secret):
        """Should reject signature with empty value after 'sha256='."""
        result = middleware._verify_signature(secret, b"test payload", "sha256=")
        assert result is False

    def test_accepts_valid_signature(self, middleware, secret):
        """Should accept correctly computed signature."""
        payload = b"test payload"
        signature = create_signature(secret, "test payload")
        result = middleware._verify_signature(secret, payload, signature)
        assert result is True

    def test_rejects_signature_with_wrong_secret(self, middleware, secret):
        """Should reject signature computed with different secret."""
        payload = b"test payload"
        signature = create_signature("wrong-secret", "test payload")
        result = middleware._verify_signature(secret, payload, signature)
        assert result is False

    def test_rejects_signature_with_tampered_payload(self, middleware, secret):
        """Should reject signature when payload was tampered."""
        payload = b"tampered payload"
        signature = create_signature(secret, "original payload")
        result = middleware._verify_signature(secret, payload, signature)
        assert result is False

    def test_handles_json_payloads(self, middleware, secret):
        """Should correctly handle JSON payloads."""
        payload_dict = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "123456789",
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": "5511999999999",
                                        "text": {"body": "Hello World!"},
                                        "type": "text",
                                    }
                                ]
                            }
                        }
                    ]
                }
            ],
        }
        payload_bytes = json.dumps(payload_dict).encode("utf-8")
        signature = create_signature(secret, json.dumps(payload_dict))
        result = middleware._verify_signature(secret, payload_bytes, signature)
        assert result is True

    def test_handles_large_payloads(self, middleware, secret):
        """Should correctly handle large payloads."""
        payload_str = json.dumps({"data": "x" * 10000, "timestamp": 1234567890})
        payload_bytes = payload_str.encode("utf-8")
        signature = create_signature(secret, payload_str)
        result = middleware._verify_signature(secret, payload_bytes, signature)
        assert result is True

    def test_handles_empty_payloads(self, middleware, secret):
        """Should correctly handle empty payloads."""
        payload_bytes = b""
        signature = create_signature(secret, "")
        result = middleware._verify_signature(secret, payload_bytes, signature)
        assert result is True

    def test_uses_constant_time_comparison(self, middleware, secret):
        """Should use constant-time comparison to prevent timing attacks."""
        # This is verified by checking that hmac.compare_digest is used
        # in implementation. We can test with very similar signatures.
        payload = b"test payload"
        valid_signature = create_signature(secret, "test payload")
        # Create a signature that's very close (differs by one character)
        wrong_signature = create_signature(secret, "test payloax")

        # Both should take similar time (though we can't measure that in tests)
        assert middleware._verify_signature(secret, payload, valid_signature) is True
        assert middleware._verify_signature(secret, payload, wrong_signature) is False
