# Meta WhatsApp Webhook Echo - Python

FastAPI application that receives and validates Meta (Facebook) WhatsApp webhook events.

## Features

- WhatsApp webhook verification endpoint
- Webhook signature validation using HMAC-SHA256
- Echo/logging of received webhook payloads
- Built with FastAPI and stdlib (minimal dependencies)

## Requirements

- Python 3.10+
- uv (package manager)

## Setup

### 1. Install uv (if not already installed)

```bash
# On macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# On Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or with pip
pip install uv
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your values:
- `META_API_SECRET`: Get from Facebook App Dashboard → Settings → Basic → App Secret
- `META_WH_TOKEN`: Create your own secure random string

## Development

### Run the server

```bash
uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Or use the shortcut:

```bash
uv run python src/main.py
```

The server will be available at `http://localhost:8000`

### Run tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src

# Run specific test file
uv run pytest tests/test_signature_verification.py
```

## API Endpoints

- `GET /message` - Health check endpoint
- `GET /meta/whatsapp/webhook` - Webhook verification endpoint
- `POST /meta/whatsapp/webhook` - Webhook event receiver (with signature validation)

## Webhook Configuration in Meta

1. Go to your Facebook App Dashboard
2. Navigate to WhatsApp → Configuration → Webhooks
3. Set Callback URL to: `https://your-domain.com/meta/whatsapp/webhook`
4. Set Verify Token to same value as your `META_WH_TOKEN`
5. Subscribe to webhook events you need

## Testing

### Webhook Verification

```bash
curl "http://localhost:8000/meta/whatsapp/webhook?hub.mode=subscribe&hub.verify_token=YOUR_TOKEN&hub.challenge=test123"
```

Should return: `test123`

### Webhook Event (requires valid signature)

```bash
curl -X POST "http://localhost:8000/meta/whatsapp/webhook" \
  -H "Content-Type: application/json" \
  -H "X-Hub-Signature-256: sha256=YOUR_SIGNATURE" \
  -d '{"test": "payload"}'
```

## Deployment

The application can be deployed to any platform that supports Python ASGI applications:

- Docker
- Railway
- Render
- Fly.io
- Heroku (with gunicorn)

### Docker Example

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy project files
COPY . .

# Install dependencies
RUN uv sync --frozen

# Expose port
EXPOSE 8000

# Run the application
CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Security Notes

- Never commit `.env` files to version control
- The `META_API_SECRET` should always be treated as sensitive
- Use environment variables or secret management in production
- The webhook signature validation prevents unauthorized requests

---

**Note:** For complete Docker deployment guide, see [DOCKER.md](./DOCKER.md).

### Docker Quick Start

```bash
# Production
docker-compose up -d

# Development with hot-reload
docker-compose -f docker-compose.dev.yml up -d
```
