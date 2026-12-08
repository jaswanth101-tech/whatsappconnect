# Docker Deployment Guide

Complete guide for deploying Meta WhatsApp Webhook Echo with Docker.

## Docker Files Overview

- `Dockerfile` - Multi-stage production Dockerfile
- `docker-compose.yml` - Production configuration with .env support
- `docker-compose.prod.yml` - Production-specific overrides
- `docker-compose.dev.yml` - Development configuration with hot-reload
- `.dockerignore` - Files to exclude from Docker build context

## Quick Start

### Build and Run Locally

```bash
# Build image
docker build -t meta-webhook-echo:latest .

# Run container
docker run -d \
  --name meta-webhook-echo \
  -p 8000:8000 \
  -e META_API_SECRET=your_secret \
  -e META_WH_TOKEN=your_token \
  meta-webhook-echo:latest

# Check logs
docker logs -f meta-webhook-echo

# Stop container
docker stop meta-webhook-echo

# Remove container
docker rm meta-webhook-echo
```

### Using Docker Compose

```bash
# Production (use .env file)
docker-compose up -d

# Development (with hot-reload)
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

## Dockerfile Details

### Multi-Stage Build

The Dockerfile uses a two-stage build:

**Stage 1: Builder**
- Installs build tools (gcc)
- Installs uv package manager
- Creates virtual environment
- Installs project dependencies

**Stage 2: Runner**
- Minimal Python 3.13 slim image
- Only installs runtime dependencies (curl for health check)
- Copies venv and source code
- Runs as non-root user for security
- Final image size: ~150MB

### Security Features

- **Non-root user**: Runs as `appuser` (UID 1000)
- **Minimal base**: Uses `python:3.13-slim` instead of full image
- **Resource limits**: Configured in docker-compose
- **Health checks**: Built-in liveness probe

### Environment Variables

The Docker image accepts these environment variables:

| Variable | Required | Description | Default |
|-----------|-----------|-------------|----------|
| `META_API_SECRET` | Yes | Meta app secret for webhook signature validation | `""` |
| `META_WH_TOKEN` | Yes | Webhook verification token | `""` |
| `PYTHONPATH` | No | Python module search path | `/app/src` |

## Docker Compose Configurations

### Production (docker-compose.yml)

Features:
- Uses `.env` file for environment variables
- Resource limits: 0.5 CPU, 256MB RAM
- Health checks enabled
- Automatic restart policy
- Named network for isolation

```bash
# Create .env file
cat > .env << EOF
META_API_SECRET=your_meta_app_secret_here
META_WH_TOKEN=your_webhook_verify_token_here
EOF

# Start services
docker-compose up -d

# View status
docker-compose ps
```

### Production Overrides (docker-compose.prod.yml)

This file can be combined with the base configuration:

```bash
# Start with production overrides
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Development (docker-compose.dev.yml)

Features:
- Hot-reload with `--reload` flag
- Source code volume mounted for live updates
- No resource limits (full host resources)
- Suitable for local development

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# Make changes to src/, they will be reflected automatically
# View logs to see reload events
docker-compose -f docker-compose.dev.yml logs -f
```

## Docker Commands Reference

### Building Images

```bash
# Basic build
docker build -t meta-webhook-echo:latest .

# Build with no cache
docker build --no-cache -t meta-webhook-echo:latest .

# Build for multiple platforms (requires buildx)
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  -t meta-webhook-echo:latest \
  .
```

### Running Containers

```bash
# Run with environment variables
docker run -d \
  -p 8000:8000 \
  -e META_API_SECRET=secret123 \
  -e META_WH_TOKEN=token456 \
  meta-webhook-echo:latest

# Run with .env file
docker run -d \
  -p 8000:8000 \
  --env-file .env \
  meta-webhook-echo:latest

# Run with volume mount
docker run -d \
  -p 8000:8000 \
  -v ./logs:/app/logs \
  -e META_API_SECRET=secret123 \
  meta-webhook-echo:latest

# Run with custom name
docker run -d \
  --name my-webhook-server \
  -p 8000:8000 \
  -e META_API_SECRET=secret123 \
  meta-webhook-echo:latest
```

### Managing Containers

```bash
# List all containers
docker ps -a

# View logs
docker logs <container_id>
docker logs -f <container_id>  # Follow logs
docker logs --tail 100 <container_id>  # Last 100 lines

# Execute command in container
docker exec -it <container_id> bash
docker exec <container_id> curl http://localhost:8000/message

# Inspect container
docker inspect <container_id>

# Check resource usage
docker stats <container_id>

# Stop container
docker stop <container_id>

# Start stopped container
docker start <container_id>

# Restart container
docker restart <container_id>

# Remove container
docker rm <container_id>

# Force remove running container
docker rm -f <container_id>
```

### Docker Compose Commands

```bash
# Start services
docker-compose up
docker-compose up -d  # Detached mode

# Stop services
docker-compose stop

# Stop and remove containers
docker-compose down

# Stop and remove containers, networks, and volumes
docker-compose down -v

# View logs
docker-compose logs
docker-compose logs -f  # Follow
docker-compose logs -f webhook-echo  # Specific service

# Restart services
docker-compose restart

# Rebuild and restart
docker-compose up -d --build

# Pull latest images
docker-compose pull

# Scale services (only works with multiple replicas)
docker-compose up -d --scale webhook-echo=3
```

## Health Checks

The container includes a built-in health check:

```bash
# From Dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/message || exit 1
```

Check health status:

```bash
# Inspect container health
docker inspect --format='{{.State.Health.Status}}' meta-webhook-echo

# View health log
docker inspect --format='{{json .State.Health}}' meta-webhook-echo | jq
```

## Resource Limits

Production configuration includes resource limits:

```yaml
deploy:
  resources:
    limits:
      cpus: "0.5"
      memory: 256M
    reservations:
      cpus: "0.25"
      memory: 128M
```

Adjust based on your traffic:

- **Low traffic** (< 100 requests/min): 0.25 CPU, 128MB RAM
- **Medium traffic** (100-1000 requests/min): 0.5 CPU, 256MB RAM
- **High traffic** (> 1000 requests/min): 1-2 CPU, 512MB-1GB RAM

For high traffic, use horizontal scaling (multiple replicas) instead of increasing resource limits.

## Networking

### Container Networks

```bash
# List networks
docker network ls

# Inspect network
docker network inspect <network_name>

# Connect container to network
docker network connect <network_name> <container_id>
```

### Reverse Proxy (Nginx)

Configure Nginx to proxy to the Docker container:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /meta/whatsapp/webhook {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Pass through all headers (important for X-Hub-Signature-256)
        proxy_pass_request_headers on;
    }

    location /message {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
    }
}
```

If using Docker Compose, use service name:

```nginx
location / {
    proxy_pass http://webhook-echo:8000;
}
```

## Production Deployment

### Deploy to Docker Hub

```bash
# Tag image
docker tag meta-webhook-echo:latest yourusername/meta-webhook-echo:latest
docker tag meta-webhook-echo:latest yourusername/meta-webhook-echo:v1.0.0

# Login to Docker Hub
docker login

# Push image
docker push yourusername/meta-webhook-echo:latest
docker push yourusername/meta-webhook-echo:v1.0.0
```

### Deploy to Private Registry

```bash
# Login to private registry
docker login registry.example.com

# Tag and push
docker tag meta-webhook-echo:latest registry.example.com/meta-webhook-echo:latest
docker push registry.example.com/meta-webhook-echo:latest
```

### Using Private Registry in Docker Compose

```yaml
version: '3.8'
services:
  webhook-echo:
    image: registry.example.com/meta-webhook-echo:latest
    # ... rest of configuration
```

### Kubernetes Deployment

See README.md for full Kubernetes deployment guide.

Quick deploy:

```bash
# Build and push to registry
docker build -t your-registry.com/meta-webhook-echo:latest .
docker push your-registry.com/meta-webhook-echo:latest

# Apply Kubernetes deployment
kubectl apply -f k8s-deployment.yaml

# Check status
kubectl get pods -l app=meta-webhook-echo
kubectl logs -l app=meta-webhook-echo
```

## Troubleshooting

### Container Won't Start

```bash
# Check logs
docker logs meta-webhook-echo

# Check for port conflicts
docker ps  # See what's running
lsof -i :8000  # Check what's using port 8000

# Verify environment variables
docker inspect meta-webhook-echo | jq '.[0].Config.Env'
```

### Health Check Failing

```bash
# Check if health endpoint works
docker exec meta-webhook-echo curl http://localhost:8000/message

# View health check logs
docker inspect --format='{{json .State.Health.Log}}' meta-webhook-echo | jq
```

### Permission Issues

```bash
# Run as root to debug
docker run -d \
  --user root \
  -p 8000:8000 \
  -e META_API_SECRET=secret \
  meta-webhook-echo:latest

# Check file permissions in container
docker exec -it meta-webhook-echo ls -la /app/src
```

### Image Build Fails

```bash
# Rebuild with no cache
docker build --no-cache -t meta-webhook-echo:latest .

# Enable build kit for better error messages
DOCKER_BUILDKIT=1 docker build -t meta-webhook-echo:latest .
```

### Environment Variables Not Working

```bash
# Verify environment variables in container
docker exec meta-webhook-echo env | grep META

# Check docker-compose environment
docker-compose config  # Shows resolved configuration

# Debug with shell
docker exec -it meta-webhook-echo bash
echo $META_API_SECRET
```

## Monitoring and Logs

### Container Metrics

```bash
# Real-time stats
docker stats meta-webhook-echo

# Detailed inspection
docker inspect meta-webhook-echo
```

### Collecting Logs

```bash
# Export logs to file
docker logs meta-webhook-echo > webhook.log

# Follow logs with timestamps
docker logs -f --timestamps meta-webhook-echo

# Last N lines
docker logs --tail 100 meta-webhook-echo

# Since specific time
docker logs --since 2024-01-01T00:00:00 meta-webhook-echo
```

### Log Aggregation

For production, integrate with log aggregation services:

- **ELK Stack** (Elasticsearch, Logstash, Kibana)
- **Graylog**
- **Fluentd**
- **Loki** (Grafana)
- **CloudWatch Logs** (AWS)
- **Cloud Logging** (Google Cloud)

Example: Send logs to Loki with Promtail

```yaml
# promtail-config.yml
scrape_configs:
- job_name: docker
  docker_sd_configs:
  - host: unix:///var/run/docker.sock
  relabel_configs:
  - source_labels: ['__meta_docker_container_name']
    regex: '/(.*)'
    target_label: 'container_name'
```

## Best Practices

1. **Use specific image tags** instead of `latest` in production
   ```yaml
   image: meta-webhook-echo:v1.0.0  # Good
   image: meta-webhook-echo:latest  # Bad in production
   ```

2. **Never hardcode secrets** in Dockerfile
   ```dockerfile
   ENV META_API_SECRET=secret123  # Bad!
   # Use docker-compose or runtime environment instead
   ```

3. **Scan images for vulnerabilities**
   ```bash
   docker scan meta-webhook-echo:latest
   ```

4. **Use .dockerignore** to keep builds fast
   ```dockerignore
   .git
   tests/
   .venv/
   __pycache__/
   ```

5. **Use health checks** for auto-restart
   ```yaml
   healthcheck:
     test: ["CMD", "curl", "-f", "http://localhost:8000/message"]
     interval: 30s
     timeout: 10s
     retries: 3
   ```

6. **Set resource limits** to prevent runaway containers
   ```yaml
   deploy:
     resources:
       limits:
         memory: 256M
   ```

7. **Use non-root users** for security
   ```dockerfile
   USER appuser
   ```

8. **Run multiple replicas** for high availability
   ```bash
   docker-compose up -d --scale webhook-echo=3
   ```

9. **Use volumes** for persistent data if needed
   ```yaml
   volumes:
   - ./data:/app/data
   ```

10. **Use secrets** for sensitive data in Swarm/Kubernetes
    ```yaml
    secrets:
    - meta_api_secret
    ```
