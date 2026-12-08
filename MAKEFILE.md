# Makefile Commands

This document explains the Makefile targets available in the project.

## Quick Start

```bash
# View all available commands
make help

# Quick setup: generate tokens, install dependencies, start server
make quickstart
```

## Token Management

### `make generate-tokens`
Generate both webhook verification token and API secret (for testing).

```bash
$ make generate-tokens
Generating secure tokens...

META_WH_TOKEN=4X8k2L7mP9nQ3wR6vS1tY5uZ0jO9hI8gF2dE4cB
META_API_SECRET=a1b2c3d4e5f678901234567890abcdef1234567890abcdef

✓ Tokens generated successfully
```

### `make generate-wh-token`
Generate only the webhook verification token.

```bash
$ make generate-wh-token
Generating webhook verification token...

META_WH_TOKEN=4X8k2L7mP9nQ3wR6vS1tY5uZ0jO9hI8gF2dE4cB

✓ Webhook token generated (32 bytes, 256 bits of entropy)

Add this to your .env file:
META_WH_TOKEN=4X8k2L7mP9nQ3wR6vS1tY5uZ0jO9hI8gF2dE4cB
```

### `make generate-api-secret`
Generate API secret for testing (use Meta's actual secret in production).

```bash
$ make generate-api-secret
Generating API secret...

META_API_SECRET=a1b2c3d4e5f678901234567890abcdef1234567890abcdef

✓ API secret generated (32 bytes, 256 bits of entropy)

⚠️  In production, use secret from Meta App Dashboard!

For development, add this to .env:
META_API_SECRET=a1b2c3d4e5f678901234567890abcdef1234567890abcdef
```

### `make generate-hex-tokens`
Generate tokens in hexadecimal format.

```bash
$ make generate-hex-tokens
Generating hexadecimal tokens...

META_WH_TOKEN=a1b2c3d4e5f678901234567890abcdef1234567890abcdef1234567890abcdef
META_API_SECRET=1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef

✓ Hexadecimal tokens generated
```

### `make update-env`
Generate new tokens and update `.env` file.

**Features:**
- Backs up existing `.env` to `.env.backup`
- Creates new `.env` with generated tokens
- Overwrites existing tokens

```bash
$ make update-env
Generating tokens and updating .env file...
Backing up .env to .env.backup

✓ .env file updated with new tokens

META_WH_TOKEN=4X8k2L7mP9nQ3wR6vS1tY5uZ0jO9hI8gF2dE4cB
META_API_SECRET=a1b2c3d4e5f678901234567890abcdef1234567890abcdef
```

**Warning:** This will overwrite existing tokens in `.env`. Backup is created as `.env.backup`.

### `make print-tokens`
Print current tokens from `.env` file.

```bash
$ make print-tokens
Current tokens from .env:
META_WH_TOKEN=4X8k2L7mP9nQ3wR6vS1tY5uZ0jO9hI8gF2dE4cB
META_API_SECRET=a1b2c3d4e5f678901234567890abcdef1234567890abcdef
```

## Development

### `make install`
Create virtual environment and install dependencies.

```bash
$ make install
Installing dependencies...
Creating virtual environment...
Installing packages...
✓ Installation complete
```

### `make run`
Run development server with auto-reload.

```bash
$ make run
Starting development server on http://localhost:8000
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### `make test`
Run all tests.

```bash
$ make test
Running tests...
============================= test session starts ==============================
collected 22 items

tests/test_signature_verification.py ..........
tests/test_webhook_integration.py ......
============================== 22 passed in 0.19s
```

### `make test-cov`
Run tests with coverage report.

```bash
$ make test-cov
Running tests with coverage...
---------- coverage: platform darwin, python 3.13 -----------
Name                           Stmts   Miss  Cover   Missing
------------------------------------------------------------
src/main.py                       45      0   100%
src/middleware/meta_webhook.py     35      0   100%
------------------------------------------------------------
TOTAL                             80      0   100%
```

## Docker

### `make docker-build`
Build Docker image.

```bash
$ make docker-build
Building Docker image...
✓ Image built: meta-webhook-echo:latest
```

### `make docker-run`
Run Docker container (requires `.env` file).

```bash
$ make docker-run
Running Docker container on port 8000...
✓ Container started: meta-webhook-echo
```

### `make docker-stop`
Stop Docker containers.

```bash
$ make docker-stop
Stopping Docker containers...
✓ Containers stopped and removed
```

### `make docker-compose-up`
Start services with docker-compose.

```bash
$ make docker-compose-up
Starting services with docker-compose...
✓ Services started
```

### `make docker-compose-down`
Stop docker-compose services.

```bash
$ make docker-compose-down
Stopping docker-compose services...
✓ Services stopped
```

## Testing Webhooks

### `make health`
Check health endpoint.

```bash
$ make health
Checking health endpoint...
Hello from FastAPI!
```

### `make test-webhook-verify`
Test webhook verification endpoint (requires server running and `.env` file).

```bash
$ make test-webhook-verify
Testing webhook verification endpoint...
test123
```

### `make test-webhook-signature`
Test webhook with valid signature (requires server running and `.env` file).

```bash
$ make test-webhook-signature
Testing webhook with signature validation...
{"message":"Webhook received successfully","payload":{"test":"payload"}}
```

## Utility

### `make clean`
Clean up temporary files and cache.

```bash
$ make clean
Cleaning up...
✓ Cleanup complete
```

### `make clean-all`
Clean everything including virtual environment.

```bash
$ make clean-all
Removing virtual environment...
✓ Full cleanup complete
```

### `make lint`
Run linting with flake8 (if installed).

```bash
$ make lint
Running linter...
✓ No linting errors found
```

### `make format`
Format code with black (if installed).

```bash
$ make format
Formatting code...
✓ Code formatted
```

### `make dev-shell`
Activate virtual environment shell.

```bash
$ make dev-shell
Activating virtual environment...
# You're now in the virtual environment
```

## Complete Workflow Example

### First-Time Setup

```bash
# 1. Generate tokens and create .env file
make update-env

# 2. Install dependencies
make install

# 3. Run tests
make test

# 4. Start development server
make run

# 5. In another terminal, test webhook verification
make test-webhook-verify
```

### Docker Development Workflow

```bash
# 1. Generate tokens
make update-env

# 2. Build Docker image
make docker-build

# 3. Start container with hot-reload
make docker-run-dev

# 4. View logs
make docker-logs

# 5. Stop when done
make docker-stop
```

### Production Deployment

```bash
# 1. Generate new tokens (if needed)
make update-env

# 2. Build Docker image
make docker-build

# 3. Tag for registry
docker tag meta-webhook-echo:latest registry.example.com/meta-webhook-echo:latest

# 4. Push to registry
docker push registry.example.com/meta-webhook-echo:latest

# 5. Deploy (example with docker-compose)
make docker-compose-up
```

## Token Security

### Generated Tokens Are Secure

- **Algorithm**: Python `secrets` module (cryptographically secure)
- **Entropy**: 256 bits (32 bytes)
- **Format**: URL-safe base64 encoded
- **Uniqueness**: Generated per execution

### Which Token Goes Where

| Token | Purpose | Where to Get/Set |
|--------|----------|------------------|
| `META_WH_TOKEN` | Webhook verification (GET request) | Generated with `make generate-wh-token`, set in Meta App Dashboard |
| `META_API_SECRET` | Signature validation (POST request) | Generated with `make generate-api-secret` for testing, or get from Meta App Dashboard for production |

### Production vs Development

**Development:**
```bash
# Generate both tokens
make update-env
```

**Production:**
```bash
# Generate only webhook token (use Meta's actual API secret)
make generate-wh-token
# Then manually add META_API_SECRET from Meta App Dashboard to .env
```

### Token Rotation

To rotate tokens:

```bash
# 1. Backup current .env
cp .env .env.backup-$(date +%Y%m%d)

# 2. Generate new tokens
make update-env

# 3. Update Meta App Dashboard with new META_WH_TOKEN

# 4. Restart server
make run  # or make docker-compose-up
```

## Troubleshooting

### Makefile Not Found

```bash
# Make sure you're in the project directory
cd /path/to/meta-webhook-echo-python
make help
```

### Python Not Found

```bash
# The Makefile uses python3 by default
# To change, edit the Makefile:
PYTHON := /path/to/your/python

# Or create an alias:
alias python3=/path/to/your/python
```

### Virtual Environment Issues

```bash
# Remove and recreate
make clean-all
make install
```

### Token Already Exists

```bash
# The update-env command backs up existing .env
# Check backup:
cat .env.backup

# Or just overwrite:
make update-env
```

### Docker Compose Issues

```bash
# Clean up and restart
make docker-compose-down
make docker-compose-up

# Or view logs:
make docker-compose-logs
```

## Reference

All commands can be viewed anytime:

```bash
make help
```

For more details on token generation, see [README.md](./README.md) and [AGENTS.md](./AGENTS.md).
