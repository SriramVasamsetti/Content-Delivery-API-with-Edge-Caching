import hashlib
from io import BytesIO

import aioboto3

from app.config import get_settings

settings = get_settings()


def _get_session():
    return aioboto3.Session(
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
    )


async def upload_file(key: str, data: bytes, content_type: str) -> str:
    session = _get_session()
    async with session.client("s3", endpoint_url=settings.s3_endpoint_url) as s3:
        await s3.put_object(
            Bucket=settings.s3_bucket_name,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
    sha256_hash = hashlib.sha256(data).hexdigest()
    return sha256_hash


async def download_file(key: str) -> bytes:
    session = _get_session()
    async with session.client("s3", endpoint_url=settings.s3_endpoint_url) as s3:
        response = await s3.get_object(Bucket=settings.s3_bucket_name, Key=key)
        data = await response["Body"].read()
    return data


async def stream_file(key: str):
    session = _get_session()
    async with session.client("s3", endpoint_url=settings.s3_endpoint_url) as s3:
        response = await s3.get_object(Bucket=settings.s3_bucket_name, Key=key)
        body = response["Body"]
        while True:
            chunk = await body.read(65536)
            if not chunk:
                break
            yield chunk


async def copy_object(source_key: str, dest_key: str) -> None:
    session = _get_session()
    async with session.client("s3", endpoint_url=settings.s3_endpoint_url) as s3:
        await s3.copy_object(
            Bucket=settings.s3_bucket_name,
            CopySource={"Bucket": settings.s3_bucket_name, "Key": source_key},
            Key=dest_key,
        )


async def ensure_bucket():
    session = _get_session()
    async with session.client("s3", endpoint_url=settings.s3_endpoint_url) as s3:
        try:
            await s3.head_bucket(Bucket=settings.s3_bucket_name)
        except Exception:
            await s3.create_bucket(Bucket=settings.s3_bucket_name)
