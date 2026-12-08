.PHONY: help generate-tokens generate-wh-token generate-api-secret print-tokens update-env \
        run test build clean docker-build docker-run docker-stop \
        install lint format dev-shell check-config test-reply

# Default target
.DEFAULT_GOAL := help

# Python interpreter
PYTHON := python3
VENV := .venv
PIP := $(VENV)/bin/pip
PYTEST := PYTHONPATH=$(PWD)/src $(VENV)/bin/pytest
UVICORN := PYTHONPATH=$(PWD)/src $(VENV)/bin/uvicorn

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Meta WhatsApp Webhook Echo - Available Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

## Token Management
generate-tokens: ## Generate both webhook token and API secret
	@echo "$(YELLOW)Generating secure tokens...$(NC)"
	@echo ""
	@echo "META_WH_TOKEN=$$($(PYTHON) -c "import secrets; print(secrets.token_urlsafe(32))")"
	@echo "META_API_SECRET=$$($(PYTHON) -c "import secrets; print(secrets.token_urlsafe(32))")"
	@echo ""
	@echo "$(GREEN)✓ Tokens generated successfully$(NC)"

generate-wh-token: ## Generate webhook verification token only
	@echo "$(YELLOW)Generating webhook verification token...$(NC)"
	@TOKEN=$$($(PYTHON) -c "import secrets; print(secrets.token_urlsafe(32))"); \
	echo ""; \
	echo "META_WH_TOKEN=$$TOKEN"; \
	echo ""; \
	echo "$(GREEN)✓ Webhook token generated (32 bytes, 256 bits of entropy)$(NC)"; \
	echo ""; \
	echo "$(YELLOW)Add this to your .env file:$(NC)"; \
	echo "META_WH_TOKEN=$$TOKEN"

generate-api-secret: ## Generate API secret for testing (use Meta's actual secret in production)
	@echo "$(YELLOW)Generating API secret...$(NC)"
	@SECRET=$$($(PYTHON) -c "import secrets; print(secrets.token_urlsafe(32))"); \
	echo ""; \
	echo "META_API_SECRET=$$SECRET"; \
	echo ""; \
	echo "$(GREEN)✓ API secret generated (32 bytes, 256 bits of entropy)$(NC)"; \
	echo ""; \
	echo "$(YELLOW)⚠️  In production, use the secret from Meta App Dashboard!$(NC)"; \
	echo ""; \
	echo "For development, add this to .env:"; \
	echo "META_API_SECRET=$$SECRET"

generate-hex-tokens: ## Generate tokens in hexadecimal format
	@echo "$(YELLOW)Generating hexadecimal tokens...$(NC)"
	@echo ""
	@echo "META_WH_TOKEN=$$($(PYTHON) -c "import secrets; print(secrets.token_hex(32))")"
	@echo "META_API_SECRET=$$($(PYTHON) -c "import secrets; print(secrets.token_hex(32))")"
	@echo ""
	@echo "$(GREEN)✓ Hexadecimal tokens generated$(NC)"

print-tokens: ## Print current tokens from .env file (if exists)
	@echo "$(YELLOW)Current tokens from .env:$(NC)"
	@if [ -f .env ]; then \
		cat .env | grep -E "^META_" || echo "  No tokens found in .env"; \
	else \
		echo "  .env file does not exist"; \
	fi

update-env: ## Generate tokens and update .env file
	@echo "$(YELLOW)Generating tokens and updating .env file...$(NC)"
	@if [ -f .env ]; then \
		echo "$(YELLOW)Backing up .env to .env.backup$(NC)"; \
		cp .env .env.backup; \
	fi
	@WH_TOKEN=$$($(PYTHON) -c "import secrets; print(secrets.token_urlsafe(32))"); \
	API_SECRET=$$($(PYTHON) -c "import secrets; print(secrets.token_urlsafe(32))"); \
	echo "META_WH_TOKEN=$$WH_TOKEN" > .env; \
	echo "META_API_SECRET=$$API_SECRET" >> .env; \
	echo ""; \
	echo "$(GREEN)✓ .env file updated with new tokens$(NC)"; \
	echo ""; \
	cat .env

## Development
run: ## Run the development server
	@echo "$(YELLOW)Starting development server on http://localhost:8000$(NC)"
	@$(UVICORN) src.main:app --reload --host 0.0.0.0 --port 8000

run-prod: ## Run the production server
	@echo "$(YELLOW)Starting production server on http://localhost:8000$(NC)"
	@$(UVICORN) src.main:app --host 0.0.0.0 --port 8000 --workers 4

dev-shell: ## Activate virtual environment shell
	@echo "$(YELLOW)Activating virtual environment...$(NC)"
	@$(SHELL)

test: ## Run all tests
	@echo "$(YELLOW)Running tests...$(NC)"
	@$(PYTEST) tests/ -v

test-cov: ## Run tests with coverage report
	@echo "$(YELLOW)Running tests with coverage...$(NC)"
	@$(PYTEST) tests/ --cov=src --cov-report=term-missing

test-watch: ## Run tests in watch mode (requires pytest-watch)
	@echo "$(YELLOW)Running tests in watch mode...$(NC)"
	@$(VENV)/bin/pytest-watch tests/

lint: ## Run linting with flake8 (if installed)
	@echo "$(YELLOW)Running linter...$(NC)"
	@if [ -f $(VENV)/bin/flake8 ]; then \
		$(VENV)/bin/flake8 src/ tests/; \
	else \
		echo "$(YELLOW)flake8 not installed. Install with: pip install flake8$(NC)"; \
	fi

format: ## Format code with black (if installed)
	@echo "$(YELLOW)Formatting code...$(NC)"
	@if [ -f $(VENV)/bin/black ]; then \
		$(VENV)/bin/black src/ tests/; \
		echo "$(GREEN)✓ Code formatted$(NC)"; \
	else \
		echo "$(YELLOW)black not installed. Install with: pip install black$(NC)"; \
	fi

## Docker
docker-build: ## Build Docker image
	@echo "$(YELLOW)Building Docker image...$(NC)"
	@docker build -t meta-webhook-echo:latest .

docker-run: ## Run Docker container
	@echo "$(YELLOW)Running Docker container on port 8000...$(NC)"
	@docker run -d --name meta-webhook-echo -p 8000:8000 \
		--env-file .env \
		meta-webhook-echo:latest

docker-run-dev: ## Run Docker container with hot-reload
	@echo "$(YELLOW)Running Docker container in development mode...$(NC)"
	@docker-compose -f docker-compose.dev.yml up -d

docker-stop: ## Stop Docker containers
	@echo "$(YELLOW)Stopping Docker containers...$(NC)"
	@docker stop meta-webhook-echo 2>/dev/null || true
	@docker rm meta-webhook-echo 2>/dev/null || true
	@docker-compose -f docker-compose.dev.yml down 2>/dev/null || true

docker-logs: ## Show Docker container logs
	@docker logs -f meta-webhook-echo

docker-compose-up: ## Start services with docker-compose
	@echo "$(YELLOW)Starting services with docker-compose...$(NC)"
	@docker-compose up -d

docker-compose-down: ## Stop services with docker-compose
	@echo "$(YELLOW)Stopping docker-compose services...$(NC)"
	@docker-compose down

docker-compose-logs: ## Show docker-compose logs
	@docker-compose logs -f

## Installation
install: ## Install dependencies
	@echo "$(YELLOW)Installing dependencies...$(NC)"
	@if [ ! -d $(VENV) ]; then \
		echo "$(YELLOW)Creating virtual environment...$(NC)"; \
		$(PYTHON) -m venv $(VENV); \
	fi
	@echo "$(YELLOW)Installing packages...$(NC)"
	@$(PIP) install --upgrade pip
	@$(PIP) install -e .
	@$(PIP) install pytest pytest-asyncio httpx
	@echo "$(GREEN)✓ Installation complete$(NC)"

## Utility
clean: ## Clean up temporary files and cache
	@echo "$(YELLOW)Cleaning up...$(NC)"
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type f -name "*.pyd" -delete 2>/dev/null || true
	@rm -rf .pytest_cache 2>/dev/null || true
	@rm -rf .coverage 2>/dev/null || true
	@rm -rf htmlcov 2>/dev/null || true
	@rm -rf *.egg-info 2>/dev/null || true
	@rm -rf dist build 2>/dev/null || true
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

clean-all: clean ## Clean everything including virtual environment
	@echo "$(YELLOW)Removing virtual environment...$(NC)"
	@rm -rf $(VENV) 2>/dev/null || true
	@echo "$(GREEN)✓ Full cleanup complete$(NC)"

## Meta Webhook Testing
test-webhook-verify: ## Test webhook verification endpoint
	@echo "$(YELLOW)Testing webhook verification endpoint...$(NC)"
	@if [ -f .env ]; then \
		eval $$(cat .env | grep -E "^META_WH_TOKEN=" | sed 's/ //g'); \
		curl "http://localhost:8000/meta/whatsapp/webhook?hub.mode=subscribe&hub.verify_token=$$META_WH_TOKEN&hub.challenge=test123"; \
	else \
		echo "$(RED)Error: .env file not found. Run 'make update-env' first.$(NC)"; \
	fi

test-webhook-signature: ## Test webhook with valid signature (requires running server)
	@echo "$(YELLOW)Testing webhook with signature validation...$(NC)"
	@if [ -f .env ]; then \
		eval $$(cat .env | sed 's/ //g'); \
		PAYLOAD='{"test": "payload"}'; \
		SIGNATURE=$$($(PYTHON) -c "import hmac, hashlib; import os; secret=os.getenv('META_API_SECRET', ''); print('sha256=' + hmac.new(secret.encode(), PAYLOAD.encode(), hashlib.sha256).hexdigest())" && echo ""; \
		curl -X POST "http://localhost:8000/meta/whatsapp/webhook" \
			-H "Content-Type: application/json" \
			-H "X-Hub-Signature-256: $$SIGNATURE" \
			-d "$$PAYLOAD"; \
	else \
		echo "$(RED)Error: .env file not found. Run 'make update-env' first.$(NC)"; \
	fi

health: ## Check health endpoint
	@echo "$(YELLOW)Checking health endpoint...$(NC)"
	@curl http://localhost:8000/message
	@echo ""

check-config: ## Check if all required environment variables are set
	@echo "$(YELLOW)Checking environment variables in .env...$(NC)"
	@echo ""
	@if [ -f .env ]; then \
		if grep -q "^META_WH_TOKEN=" .env; then \
			echo "$(GREEN)✓$(NC) META_WH_TOKEN: Set"; \
		else \
			echo "$(RED)✗$(NC) META_WH_TOKEN: $(YELLOW)NOT SET$(NC)"; \
		fi; \
		if grep -q "^META_API_SECRET=" .env; then \
			echo "$(GREEN)✓$(NC) META_API_SECRET: Set"; \
		else \
			echo "$(RED)✗$(NC) META_API_SECRET: $(YELLOW)NOT SET$(NC)"; \
		fi; \
		if grep -q "^META_ACCESS_TOKEN=" .env; then \
			echo "$(GREEN)✓$(NC) META_ACCESS_TOKEN: Set"; \
		else \
			echo "$(RED)✗$(NC) META_ACCESS_TOKEN: $(YELLOW)NOT SET$(NC) (needed for auto-reply)"; \
		fi; \
		if grep -q "^META_PHONE_NUMBER_ID=" .env; then \
			echo "$(GREEN)✓$(NC) META_PHONE_NUMBER_ID: Set"; \
		else \
			echo "$(RED)✗$(NC) META_PHONE_NUMBER_ID: $(YELLOW)NOT SET$(NC) (needed for auto-reply)"; \
		fi; \
	else \
		echo "$(RED)✗$(NC) .env file not found!"; \
	fi
	@echo ""
	@echo "$(YELLOW)To configure auto-reply:$(NC)"
	@echo "1. Get META_ACCESS_TOKEN from: https://developers.facebook.com/apps/ → WhatsApp → API Setup → Generate Token"
	@echo "2. Get META_PHONE_NUMBER_ID from: https://developers.facebook.com/apps/ → WhatsApp → API Setup (next to phone number)"
	@echo "3. Add to .env file or run: make update-env"
	@echo "4. See AUTO_REPLY.md for complete guide"

test-reply: ## Test auto-reply with simulated webhook (requires running server)
	@echo "$(YELLOW)Testing auto-reply with simulated webhook...$(NC)"
	@echo ""
	@if [ -f .env ]; then \
		eval $$(cat .env | sed 's/ //g'); \
		if [ -z "$$META_ACCESS_TOKEN" ] || [ -z "$$META_PHONE_NUMBER_ID" ]; then \
			echo "$(RED)✗ Auto-reply not configured!$(NC)"; \
			echo "$(YELLOW)Run 'make check-config' to see what's missing.$(NC)"; \
		else \
			echo "$(GREEN)✓ Auto-reply is configured$(NC)"; \
			echo ""; \
			echo "$(YELLOW)Test by sending a message to your WhatsApp number.$(NC)"; \
			echo "Check server logs for auto-reply details."; \
		fi; \
	else \
		echo "$(RED)✗ .env file not found!$(NC)"; \
		echo "$(YELLOW)Run 'make update-env' to create .env file.$(NC)"; \
	fi

## Quick Start
quickstart: update-env install run ## Setup and run the application (generates tokens, installs deps, starts server)
	@echo ""
	@echo "$(GREEN)✓ Application is running on http://localhost:8000$(NC)"
	@echo "$(YELLOW)Press Ctrl+C to stop$(NC)"
