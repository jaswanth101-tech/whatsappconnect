"""
Webhook signature validation middleware for Meta (Facebook) webhooks.

Meta uses HMAC-SHA256 to sign webhook payloads.
The signature is sent in the X-Hub-Signature-256 header.
"""

import hashlib
import hmac
import json
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class WebhookSignatureMiddleware(BaseHTTPMiddleware):
    """
    Middleware to validate Meta webhook signatures.

    This middleware:
    1. Reads the request body as bytes
    2. Validates the HMAC-SHA256 signature from X-Hub-Signature-256 header
    3. Attaches the parsed JSON payload to request.state.webhook_payload
    4. Returns 403 if signature is invalid or missing

    The signature validation happens BEFORE the body is parsed as JSON,
    ensuring we have the raw bytes for HMAC verification.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip signature validation for GET requests (webhook verification)
        if request.method == "GET":
            return await call_next(request)

        # Only apply to webhook endpoint
        if not request.url.path.startswith("/meta/whatsapp/webhook"):
            return await call_next(request)

        # Read raw request body
        body_bytes = await request.body()

        # Get signature from header
        signature_header = request.headers.get("X-Hub-Signature-256")

        if not signature_header:
            print("❌ Missing X-Hub-Signature-256 header")
            return JSONResponse(
                status_code=403, content={"error": "Missing signature header"}
            )

        # Get secret from app state
        secret = request.app.state.META_API_SECRET

        # Debug: Log signature validation
        print(f"\n📥 Webhook POST request:")
        print(f"   - Body length: {len(body_bytes)} bytes")
        print(f"   - Signature header: {signature_header[:50]}...")
        print(f"   - META_API_SECRET: {secret[:20]}..." if secret else "   - META_API_SECRET: [EMPTY]")

        # Validate signature
        is_valid = self._verify_signature(secret, body_bytes, signature_header)
        print(f"   - Signature valid: {is_valid}")

        if not is_valid:
            print("❌ Signature validation failed!")
            print(f"   Possible causes:")
            print(f"   1. META_API_SECRET is not the App Secret from Meta Dashboard")
            print(f"   2. META_API_SECRET is an Access Token (starts with EAAM/EAA), not App Secret")
            print(f"   3. Get App Secret from: https://developers.facebook.com/apps/ → App → Settings → Basic")
            return JSONResponse(status_code=403, content={"error": "Invalid signature"})

        print("✅ Signature validation successful!")

        # Parse JSON and attach to request state
        try:
            payload = json.loads(body_bytes.decode("utf-8"))
            request.state.webhook_payload = payload
            print(f"   - Payload parsed successfully")
        except json.JSONDecodeError:
            # If JSON parsing fails, continue without attaching payload
            # The handler will handle parsing errors
            pass

        # Continue to the next middleware/route handler
        response = await call_next(request)
        return response

    def _verify_signature(
        self, secret: str, payload: bytes, signature_header: str
    ) -> bool:
        """
        Verify HMAC-SHA256 signature.

        Args:
            secret: Meta app secret
            payload: Raw request body bytes
            signature_header: Value from X-Hub-Signature-256 header

        Returns:
            True if signature is valid, False otherwise
        """
        if not signature_header:
            return False

        # Extract signature from header (format: "sha256=<hex_signature>")
        parts = signature_header.split("sha256=")
        if len(parts) != 2 or not parts[1]:
            return False

        received_signature = parts[1]

        # Calculate expected signature
        expected_signature = hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()

        # Compare signatures using constant-time comparison
        try:
            return hmac.compare_digest(expected_signature, received_signature)
        except Exception:
            return False
