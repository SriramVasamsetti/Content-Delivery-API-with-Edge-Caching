import os
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@postgres:5432/content_api",
    )
    s3_endpoint_url: str = os.getenv("S3_ENDPOINT_URL", "http://minio:9000")
    s3_access_key: str = os.getenv("S3_ACCESS_KEY", "minioadmin")
    s3_secret_key: str = os.getenv("S3_SECRET_KEY", "minioadmin")
    s3_bucket_name: str = os.getenv("S3_BUCKET_NAME", "content-assets")
    s3_region: str = os.getenv("S3_REGION", "us-east-1")
    cloudflare_zone_id: str = os.getenv("CLOUDFLARE_ZONE_ID", "")
    cloudflare_api_token: str = os.getenv("CLOUDFLARE_API_TOKEN", "")
    token_expiry_minutes: int = int(os.getenv("TOKEN_EXPIRY_MINUTES", "5"))
    allowed_origins: str = os.getenv("ALLOWED_ORIGINS", "*")
    bypass_origin_check: bool = False

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
