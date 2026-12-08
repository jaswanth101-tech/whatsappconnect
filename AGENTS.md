# AGENTS.md

This document provides essential information for agents working in this Python codebase.

## Project Overview

Meta WhatsApp Webhook Echo - A FastAPI application that receives, validates, and echoes Meta (Facebook) WhatsApp webhook events. Designed to run on any platform (not tied to Cloudflare).

**Tech Stack:**
- Runtime: Python 3.10+
- Framework: FastAPI (ASGI web framework)
- Package Manager: uv
- Server: Uvicorn
- Testing: Pytest with pytest-asyncio
- Dependencies: Minimal - only FastAPI, Uvicorn, httpx (for testing)

## Essential Commands

```bash
# Install dependencies
uv sync

# Run development server
uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Or run via main.py
uv run python src/main.py

# Run tests
uv run pytest

# Run tests with coverage
uv run pytest --cov=src

# Run specific test file
uv run pytest tests/test_signature_verification.py

# Run tests in verbose mode
uv run pytest -v

# Run with watch mode (requires pytest-watch)
uv run pytest-watch
```

## Project Structure

```
src/
├── __init__.py                   # Package marker
├── main.py                      # FastAPI application - routes and app initialization
└── middleware/
    ├── __init__.py              # Package marker
    └── meta_webhook.py         # Webhook signature validation middleware

tests/
├── __init__.py                 # Package marker
├── test_signature_verification.py  # Unit tests for signature logic
└── test_webhook_integration.py   # Integration tests for endpoints

pyproject.toml                  # Project config with uv and dependencies
pytest.ini                      # Pytest configuration
.env.example                    # Environment variables template
README.md                       # Project documentation
```

## Code Organization & Patterns

### FastAPI App Initialization

```python
from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI(title="App Name")

# Add middleware
app.add_middleware(MyMiddleware)
```

### Route Handlers

FastAPI uses dependency injection and type hints:

```python
from fastapi import Request, Query, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse

@app.get("/endpoint")
async def get_handler(
    param: str = Query(..., alias="query_param"),
    request: Request = None,
):
    # Access app state
    my_var = request.app.state.MY_VAR

    # Return plain text
    return PlainTextResponse("Hello")

    # Or return JSON
    return JSONResponse({"key": "value"})

    # Or raise HTTP error
    raise HTTPException(status_code=403, detail="Invalid")
```

### Middleware Pattern

Use Starlette's `BaseHTTPMiddleware`:

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

class MyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Pre-processing logic
        if request.method == "GET":
            return await call_next(request)

        # Read request body (must do this before handler)
        body = await request.body()

        # Logic
        if not self._validate(body):
            return JSONResponse(status_code=403, content={"error": "message"})

        # Store data in request state
        request.state.my_data = body

        # Call next middleware/handler
        response = await call_next(request)

        # Post-processing logic
        return response
```

### Query Parameters

FastAPI automatically parses query parameters:

```python
@app.get("/endpoint")
async def handler(
    hub_mode: str = Query(..., alias="hub.mode"),  # Required parameter
    hub_verify_token: str = Query(..., alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),  # Optional
):
    pass
```

- `Query(...)` = Required parameter
- `Query(None)` = Optional parameter
- `alias="hub.mode"` maps query param `hub.mode` to variable `hub_mode`

### Request Body

For POST requests with JSON body:

```python
@app.post("/endpoint")
async def handler(request: Request):
    # Read as JSON
    payload = await request.json()

    # Or read as bytes (for signature validation)
    body_bytes = await request.body()
```

**CRITICAL**: Once you read the body (via `json()` or `body()`), it's consumed and cannot be read again. The middleware reads the body as bytes for validation, then attaches the parsed JSON to `request.state`.

## Webhook Signature Validation

Meta webhooks use HMAC-SHA256 signatures in the `X-Hub-Signature-256` header.

### Signature Validation Pattern

```python
import hashlib
import hmac

def _verify_signature(secret: str, payload: bytes, signature_header: str) -> bool:
    """Verify HMAC-SHA256 signature."""
    if not signature_header:
        return False

    # Extract signature (format: "sha256=<hex_digest>")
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

    # Use constant-time comparison to prevent timing attacks
    return hmac.compare_digest(expected_signature, received_signature)
```

### Middleware Implementation

The middleware:
1. Reads raw request body as bytes
2. Validates HMAC-SHA256 signature
3. Parses JSON and attaches to `request.state.webhook_payload`
4. Returns 403 if validation fails
5. Skips validation for GET requests (webhook verification endpoint)

```python
async def dispatch(self, request: Request, call_next):
    # Skip for GET requests
    if request.method == "GET":
        return await call_next(request)

    # Only apply to webhook endpoint
    if not request.url.path.startswith("/meta/whatsapp/webhook"):
        return await call_next(request)

    # Read raw body
    body_bytes = await request.body()
    signature_header = request.headers.get("X-Hub-Signature-256")

    if not signature_header:
        return JSONResponse(status_code=403, content={"error": "Missing signature"})

    secret = request.app.state.META_API_SECRET

    if not self._verify_signature(secret, body_bytes, signature_header):
        return JSONResponse(status_code=403, content={"error": "Invalid signature"})

    # Parse JSON and attach to request state
    try:
        import json
        payload = json.loads(body_bytes.decode("utf-8"))
        request.state.webhook_payload = payload
    except json.JSONDecodeError:
        pass

    return await call_next(request)
```

### Accessing Middleware Data in Handlers

```python
@app.post("/meta/whatsapp/webhook")
async def receive_webhook(request: Request):
    # Get payload that middleware parsed
    payload = getattr(request.state, "webhook_payload", None)

    if payload is None:
        # Fallback: read body if middleware didn't parse it
        payload = await request.json()

    return JSONResponse(content={"message": "success", "payload": payload})
```

## Environment Variables

### Required Variables

- `META_API_SECRET`: Meta app secret (from Facebook App Dashboard → Settings → Basic)
  - Used for webhook signature validation
  - Should always be treated as sensitive
  - Must be set in production environment

- `META_WH_TOKEN`: Webhook verification token
  - Used during webhook registration with Meta
  - Less sensitive but should still be secured
  - Can be set in environment variables

### Loading Environment Variables

Environment variables are loaded at startup:

```python
import os

@app.on_event("startup")
async def startup_event():
    """Initialize application state from environment variables."""
    app.state.META_API_SECRET = os.getenv("META_API_SECRET", "")
    app.state.META_WH_TOKEN = os.getenv("META_WH_TOKEN", "")
```

Access them in handlers/middleware:

```python
secret = request.app.state.META_API_SECRET
token = request.app.state.META_WH_TOKEN
```

### Local Development

Use `.env` file (gitignored):

```bash
cp .env.example .env
# Edit .env with your values
```

Install `python-dotenv` if needed (not in current dependencies):

```bash
uv add python-dotenv
```

Then add to `main.py`:

```python
from dotenv import load_dotenv

load_dotenv()  # Load .env file
```

### Production

Set environment variables via:
- Docker: `ENV META_API_SECRET=value`
- Railway/Render/Fly: Dashboard settings
- Heroku: `heroku config:set META_API_SECRET=value`

## Testing Patterns

### Test Configuration

Pytest is configured in `pytest.ini`:
- `testpaths = ["tests"]` - Look for tests in tests directory
- `python_files = ["test_*.py"]` - Match test files
- `asyncio_mode = "auto"` - Enable async tests

### Unit Tests

Test individual functions/classes in isolation:

```python
import pytest
from src.middleware.meta_webhook import WebhookSignatureMiddleware

class TestSignatureVerification:
    @pytest.fixture
    def middleware(self):
        return WebhookSignatureMiddleware(app=None)

    def test_valid_signature(self, middleware):
        result = middleware._verify_signature("secret", b"payload", "sha256=abc...")
        assert result is True
```

### Integration Tests

Test full FastAPI application:

```python
from fastapi.testclient import TestClient
from src.main import app

@pytest.fixture
def client():
    # Set environment variables
    import os
    os.environ["META_API_SECRET"] = "test"
    os.environ["META_WH_TOKEN"] = "token"

    # Initialize app state
    app.state.META_API_SECRET = os.getenv("META_API_SECRET")
    app.state.META_WH_TOKEN = os.getenv("META_WH_TOKEN")

    with TestClient(app) as test_client:
        yield test_client

def test_endpoint(self, client):
    response = client.get("/message")
    assert response.status_code == 200
```

### Signature Testing Helper

```python
import hashlib
import hmac

def create_signature(secret: str, payload: str) -> str:
    """Create valid HMAC-SHA256 signature for testing."""
    digest = hmac.new(
        secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"sha256={digest}"

# Use in tests
payload = '{"test": "data"}'
signature = create_signature("test-secret", payload)
response = client.post(
    "/webhook",
    content=payload,
    headers={"X-Hub-Signature-256": signature},
)
```

### Making Requests with TestClient

```python
# GET with query parameters
response = client.get(
    "/meta/whatsapp/webhook",
    params={
        "hub.mode": "subscribe",
        "hub.verify_token": "token",
        "hub.challenge": "test",
    },
)

# POST with raw body
response = client.post(
    "/webhook",
    content='{"test": "payload"}',
    headers={"Content-Type": "application/json"},
)

# POST with JSON (automatic serialization)
response = client.post(
    "/webhook",
    json={"test": "payload"},
)

# With custom headers
response = client.post(
    "/webhook",
    json={"test": "payload"},
    headers={"X-Custom-Header": "value"},
)
```

## uv Package Manager

### Project Setup

```toml
# pyproject.toml
[project]
name = "my-app"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn>=0.32.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.24.0",
]

[tool.uv]
dev-dependencies = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.24.0",
]
```

### Common Commands

```bash
# Install dependencies
uv sync

# Add a dependency
uv add fastapi

# Add dev dependency
uv add --dev pytest

# Run a command in the project environment
uv run pytest
uv run python src/main.py

# Run with auto-reload
uv run uvicorn src.main:app --reload

# Create virtual environment
uv venv

# Activate virtual environment (manual)
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate  # Windows
```

## FastAPI Patterns

### Response Types

```python
from fastapi.responses import JSONResponse, PlainTextResponse

# JSON response
return JSONResponse(status_code=200, content={"key": "value"})

# Plain text response
return PlainTextResponse("Hello")

# Default FastAPI response (automatically determined)
return {"key": "value"}  # Returns JSON
return "Hello"  # Returns plain text
```

### Path Parameters

```python
@app.get("/items/{item_id}")
async def get_item(item_id: int):
    return {"item_id": item_id}
```

### Request Headers

```python
@app.post("/endpoint")
async def handler(request: Request):
    # Get header
    header_value = request.headers.get("X-Custom-Header")

    # Check if header exists
    if "Content-Type" in request.headers:
        pass
```

### HTTP Exception

```python
from fastapi import HTTPException

@app.get("/endpoint")
async def handler():
    if not authenticated:
        raise HTTPException(status_code=403, detail="Forbidden")
```

### Background Tasks

```python
from fastapi import BackgroundTasks

@app.post("/endpoint")
async def handler(background_tasks: BackgroundTasks):
    background_tasks.add_task(some_function, arg1, arg2)
    return {"message": "Task started"}
```

## Gotchas & Important Patterns

### 1. Request Body Consumption
Once you read the request body (via `json()` or `body()`), it cannot be read again. For signature validation:
- Middleware reads body as bytes
- Parses JSON and stores in `request.state.webhook_payload`
- Handlers should read from `request.state`, not call `request.json()` again

### 2. Middleware `call_next()`
Always `await call_next(request)` in middleware. Without it, the chain stops and the handler never executes.

### 3. Query Parameter Aliases
Meta uses query params like `hub.mode`. Use `Query(alias="hub.mode")` to map them:

```python
hub_mode: str = Query(..., alias="hub.mode")
```

### 4. Constant-Time Comparison
Always use `hmac.compare_digest()` instead of `==` for signature comparisons to prevent timing attacks:

```python
# Good
return hmac.compare_digest(expected, received)

# Bad (vulnerable to timing attacks)
return expected == received
```

### 5. Environment Variable Initialization
Environment variables are loaded in the `startup` event handler. Ensure they're accessed via `request.app.state`, not directly from `os.getenv()`.

### 6. TestClient Context
When using `TestClient`, you must initialize `app.state` because the startup event doesn't run:

```python
app.state.META_API_SECRET = os.getenv("META_API_SECRET")
app.state.META_WH_TOKEN = os.getenv("META_WH_TOKEN")
```

### 7. Async/Await
FastAPI is async. Always use `async def` for handlers and `await` for async operations:

```python
@app.get("/endpoint")
async def handler(request: Request):
    body = await request.body()  # Must await
    return {"result": body}
```

### 8. Type Hints
FastAPI uses type hints for validation and documentation:

```python
# Automatic validation and docs
async def handler(item_id: int, name: str):
    pass
```

## Common Tasks

### Adding a New Route

1. Add route handler in `src/main.py`
2. If signature validation needed, ensure middleware applies (middleware checks path)
3. Create tests in `tests/`
4. Run tests: `uv run pytest`

### Adding New Environment Variables

1. Add to `.env.example`
2. Load in `startup_event()`: `app.state.NEW_VAR = os.getenv("NEW_VAR", "")`
3. Access via `request.app.state.NEW_VAR`

### Running the Application

```bash
# Development with auto-reload
uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Production
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Adding Dependencies

```bash
# Add runtime dependency
uv add httpx

# Add dev dependency
uv add --dev pytest-cov
```

## API Endpoints

### Current Endpoints

- `GET /message` - Health check
- `GET /meta/whatsapp/webhook` - Webhook verification (Meta registration)
- `POST /meta/whatsapp/webhook` - Webhook event receiver (with signature validation)

### Webhook Verification Flow

1. Meta sends GET request to verify webhook
2. Query params: `hub.mode=subscribe`, `hub.verify_token=TOKEN`, `hub.challenge=CHALLENGE`
3. Server responds with challenge string if token matches

### Webhook Event Flow

1. Meta sends POST request with webhook payload
2. Header `X-Hub-Signature-256: sha256=<SIGNATURE>` contains HMAC-SHA256 signature
3. Middleware validates signature using `META_API_SECRET`
4. If valid, processes payload; otherwise returns 403

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Starlette Middleware](https://www.starlette.io/middleware/)
- [Pytest Documentation](https://docs.pytest.org/)
- [uv Documentation](https://docs.astral.sh/uv/)
- [Meta WhatsApp Webhooks](https://developers.facebook.com/docs/whatsapp/cloud-api/webhooks/)
