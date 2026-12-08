"""
FastAPI application for Meta WhatsApp webhook echo server.
"""

import httpx
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import JSONResponse, PlainTextResponse

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from middleware.meta_webhook import WebhookSignatureMiddleware


def load_env_file(env_path: Path = None):
    """
    Load environment variables from .env file into os.environ.
    Simple replacement for python-dotenv.
    """
    if env_path is None:
        # .env file is in project root (parent of src/)
        env_path = Path(__file__).resolve().parent.parent / ".env"

    if not env_path.exists():
        print(f"⚠️  .env file not found at: {env_path}")
        return

    print(f"📄 Loading .env from: {env_path}")
    with open(env_path) as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            # Skip empty lines and comments
            if not line or line.startswith("#"):
                continue
            # Parse KEY=VALUE
            if "=" in line:
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                # Remove quotes if present
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                os.environ[key] = value


# Load environment variables from .env file
load_env_file()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events."""
    # Initialize application state from environment variables
    app.state.META_API_SECRET = os.getenv("META_API_SECRET", "")
    app.state.META_WH_TOKEN = os.getenv("META_WH_TOKEN", "")
    app.state.META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN", "")
    app.state.META_PHONE_NUMBER_ID = os.getenv("META_PHONE_NUMBER_ID", "")

    # Debug: Print what tokens were loaded (remove in production)
    if app.state.META_WH_TOKEN:
        print(f"✅ META_WH_TOKEN loaded: {app.state.META_WH_TOKEN[:10]}...")
    else:
        print("⚠️  WARNING: META_WH_TOKEN is empty!")

    if app.state.META_API_SECRET:
        print(f"✅ META_API_SECRET loaded: {app.state.META_API_SECRET[:10]}...")
    else:
        print("⚠️  WARNING: META_API_SECRET is empty!")

    if app.state.META_ACCESS_TOKEN:
        print(f"✅ META_ACCESS_TOKEN loaded: {app.state.META_ACCESS_TOKEN[:10]}...")
    else:
        print("⚠️  WARNING: META_ACCESS_TOKEN is empty!")

    if app.state.META_PHONE_NUMBER_ID:
        print(f"✅ META_PHONE_NUMBER_ID loaded: {app.state.META_PHONE_NUMBER_ID}")
    else:
        print("⚠️  WARNING: META_PHONE_NUMBER_ID is empty!")

    # Create HTTP client for WhatsApp API calls
    app.state.http_client = httpx.AsyncClient(
        timeout=10.0,
        headers={
            "Authorization": f"Bearer {app.state.META_ACCESS_TOKEN}",
            "Content-Type": "application/json",
        },
    )

    yield

    # Cleanup: Close HTTP client
    await app.state.http_client.aclose()
    pass


app = FastAPI(
    title="Meta WhatsApp Webhook Echo",
    version="0.1.0",
    lifespan=lifespan,
)

# Add webhook signature validation middleware
app.add_middleware(WebhookSignatureMiddleware)


async def send_whatsapp_message(
    to_phone: str,
    message: str,
    phone_number_id: str,
    http_client: httpx.AsyncClient,
) -> Optional[dict]:
    """
    Send a message via WhatsApp Cloud API.

    Args:
        to_phone: Recipient's phone number (from webhook)
        message: Message text to send
        phone_number_id: Your WhatsApp Business Phone Number ID
        http_client: Async HTTP client with auth headers

    Returns:
        Response dict or None if failed
    """
    # WhatsApp Cloud API endpoint
    url = f"https://graph.facebook.com/v24.0/{phone_number_id}/messages"

    # Prepare message payload
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"body": message},
    }

    print(f"\n📤 Sending message to WhatsApp:")
    print(f"   - To: {to_phone}")
    print(f"   - Phone Number ID: {phone_number_id}")
    print(f"   - Message: {message}")
    print(f"   - URL: {url}")

    try:
        response = await http_client.post(url, json=payload)

        print(f"   - Response status: {response.status_code}")

        if response.status_code in (200, 201):
            print(f"   ✅ Message sent successfully!")
            return response.json()
        else:
            print(f"   ❌ Failed to send message!")
            print(f"   - Error: {response.text}")
            return None

    except httpx.HTTPError as e:
        print(f"   ❌ HTTP error: {e}")
        return None
    except Exception as e:
        print(f"   ❌ Unexpected error: {e}")
        return None


def extract_message_from_payload(payload: dict) -> Optional[dict]:
    """
    Extract message details from webhook payload.

    Args:
        payload: Webhook payload from Meta

    Returns:
        Dict with 'from', 'message', 'name' or None if not a message
    """
    try:
        # Check if payload contains messages
        if payload.get("object") != "whatsapp_business_account":
            return None

        entries = payload.get("entry", [])
        if not entries:
            return None

        # Get first entry
        entry = entries[0]
        changes = entry.get("changes", [])
        if not changes:
            return None

        # Get first change
        change = changes[0]
        value = change.get("value", {})

        # Check if it's a message (not a status update)
        if "messages" not in value:
            return None

        # Get first message
        messages = value.get("messages", [])
        if not messages:
            return None

        message = messages[0]

        # Extract phone number (sender)
        phone_number = message.get("from")

        # Extract message content
        message_type = message.get("type")

        if message_type == "text":
            message_content = message.get("text", {}).get("body", "")
        elif message_type == "image":
            message_content = f"[Image] {message.get('image', {}).get('caption', '')}"
        elif message_type == "audio":
            message_content = "[Audio message]"
        elif message_type == "video":
            message_content = "[Video message]"
        elif message_type == "document":
            message_content = (
                f"[Document] {message.get('document', {}).get('filename', '')}"
            )
        else:
            message_content = f"[{message_type} message]"

        # Extract sender's name if available
        name = None
        contacts = value.get("contacts", [])
        if contacts:
            profile = contacts[0].get("profile", {})
            name = profile.get("name")

        return {
            "from": phone_number,
            "message": message_content,
            "name": name,
            "type": message_type,
        }

    except Exception as e:
        print(f"❌ Error extracting message from payload: {e}")
        return None


@app.get("/message")
async def health_check():
    """Simple health check endpoint."""
    return PlainTextResponse("Hello from FastAPI!")


@app.get("/meta/whatsapp/webhook")
async def verify_webhook(
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_verify_token: str = Query(..., alias="hub.verify_token"),
    hub_challenge: str = Query(..., alias="hub.challenge"),
    request: Request = None,
):
    """
    Verify webhook endpoint for Meta (Facebook) WhatsApp webhook registration.

    Meta sends a GET request with these query parameters:
    - hub.mode: Must be "subscribe"
    - hub.verify_token: Must match META_WH_TOKEN
    - hub.challenge: Echo this back if verification succeeds
    """
    meta_wh_token = request.app.state.META_WH_TOKEN

    print(f"📥 Webhook verification request:")
    print(f"   - hub.mode: {hub_mode}")
    print(f"   - hub.verify_token: {hub_verify_token[:10]}...")
    print(
        f"   - META_WH_TOKEN: {meta_wh_token[:10]}..."
        if meta_wh_token
        else "   - META_WH_TOKEN: [EMPTY]"
    )
    print(f"   - hub.challenge: {hub_challenge[:20]}...")

    if hub_mode == "subscribe" and hub_verify_token == meta_wh_token and hub_challenge:
        print(f"✅ Webhook verification successful!")
        return PlainTextResponse(hub_challenge)
    else:
        print(f"❌ Webhook verification failed!")
        print(f"   - hub.mode matches 'subscribe': {hub_mode == 'subscribe'}")
        print(f"   - Tokens match: {hub_verify_token == meta_wh_token}")
        print(f"   - Challenge present: {bool(hub_challenge)}")
        raise HTTPException(status_code=403, detail="Invalid request")


@app.post("/meta/whatsapp/webhook")
async def receive_webhook(request: Request):
    """
    Receive and respond to webhook events from Meta WhatsApp.

    The middleware will validate the signature before this handler executes.
    """
    # The middleware has already validated the signature
    # and stored the parsed body in request.state
    payload = getattr(request.state, "webhook_payload", None)

    if payload is None:
        # Fallback: read body if middleware didn't parse it
        payload = await request.json()

    print(f"\n📥 Webhook received:")
    print(f"   - Payload object: {payload.get('object', 'unknown')}")

    # Extract message details
    message_info = extract_message_from_payload(payload)

    if message_info:
        # We received a message - let's respond!
        sender_phone = message_info["from"]
        original_message = message_info["message"]
        sender_name = message_info["name"]
        message_type = message_info["type"]

        print(f"\n📩 Message received from WhatsApp:")
        print(f"   - From: {sender_phone}")
        print(f"   - Name: {sender_name}")
        print(f"   - Type: {message_type}")
        print(f"   - Content: {original_message}")

        # Prepare reply message
        reply = f'👋 Hello! I received your message:\n\n"{original_message}"\n\nType: {message_type}'
        if sender_name:
            reply = f'👋 Hi {sender_name}!\n\nI received your message:\n\n"{original_message}"\n\nType: {message_type}'

        # Get config from app state
        phone_number_id = request.app.state.META_PHONE_NUMBER_ID
        http_client = request.app.state.http_client

        # Check if we have the required config
        if not phone_number_id:
            print("❌ META_PHONE_NUMBER_ID is not set! Cannot send reply.")
            print("   Add META_PHONE_NUMBER_ID to .env file")
        elif not request.app.state.META_ACCESS_TOKEN:
            print("❌ META_ACCESS_TOKEN is not set! Cannot send reply.")
            print("   Add META_ACCESS_TOKEN to .env file")
        else:
            # Send reply via WhatsApp Cloud API
            print("\n📤 Sending automated reply...")
            await send_whatsapp_message(
                to_phone=sender_phone,
                message=reply,
                phone_number_id=phone_number_id,
                http_client=http_client,
            )
    else:
        # Not a message (could be a status update or other event)
        print(f"ℹ️  Webhook received (not a message):")
        print(f"   - Payload keys: {list(payload.keys())}")

    return JSONResponse(
        status_code=200,
        content={
            "message": "Webhook received successfully",
            "payload": payload,
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
