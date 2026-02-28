# High-Performance Content Delivery API

A production-grade content delivery API built with FastAPI, PostgreSQL, S3-compatible storage (MinIO), and Cloudflare CDN integration. Supports strong ETag-based conditional requests, immutable versioned assets, private token-gated access, and granular CDN cache purging.

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development without Docker)

### Run with Docker

```bash
# Clone and enter the project
cd content-delivery-api

# Copy environment file
cp .env.example .env

# Build and start all services
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

- Swagger UI: `http://localhost:8000/docs`
- MinIO Console: `http://localhost:9001` (minioadmin / minioadmin)

### Run Tests

```bash
docker-compose run --rm app pytest -v
```

### Run Benchmark

```bash
docker-compose run --rm app python scripts/run_benchmark.py
```

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@postgres:5432/content_api` | PostgreSQL connection string |
| `S3_ENDPOINT_URL` | `http://minio:9000` | S3-compatible endpoint |
| `S3_ACCESS_KEY` | `minioadmin` | S3 access key |
| `S3_SECRET_KEY` | `minioadmin` | S3 secret key |
| `S3_BUCKET_NAME` | `content-assets` | S3 bucket name |
| `S3_REGION` | `us-east-1` | S3 region |
| `CLOUDFLARE_ZONE_ID` | `` | Cloudflare zone ID for cache purging |
| `CLOUDFLARE_API_TOKEN` | `` | Cloudflare API token |
| `TOKEN_EXPIRY_MINUTES` | `5` | Default access token expiry |
| `BYPASS_ORIGIN_CHECK` | `false` | Bypass CF-Connecting-IP check for local dev |

## Project Structure

```
app/
  main.py           - FastAPI application entry point
  config.py         - Pydantic settings
  database.py       - SQLAlchemy async engine and session
  models.py         - SQLAlchemy ORM models
  schemas.py        - Pydantic response schemas
  services/         - Business logic layer
  routers/          - API route handlers
  utils/            - ETag computation, security middleware
tests/              - pytest async test suite
scripts/            - Benchmark runner
docs/               - Project documentation
```
