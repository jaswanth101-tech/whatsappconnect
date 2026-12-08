# Dockerfile
# Multi-stage Dockerfile for production deployment

## Stage 1: Builder
FROM python:3.13-slim AS builder

# Set working directory
WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install uv package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency definitions
COPY pyproject.toml ./

# Create virtual environment and install dependencies
RUN uv venv /opt/venv && \
    . /opt/venv/bin/activate && \
    uv pip install --no-cache-dir .

## Stage 2: Runner
FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Copy virtual environment from builder
COPY --from=builder --chown=appuser:appuser /opt/venv /opt/venv

# Copy source code
COPY --chown=appuser:appuser src ./src

# Set environment
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONPATH="/app/src:$PATH"

# Environment variables (can be overridden at runtime)
ENV META_API_SECRET=""
ENV META_WH_TOKEN=""

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/message || exit 1

# Expose port
EXPOSE 8000

# Run with uvicorn (production settings)
# - Single worker is fine for this simple app
# - Use multiple replicas (k8s/docker-compose) for horizontal scaling
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
