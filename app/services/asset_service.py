import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Asset, AssetVersion
from app.services import storage_service
from app.utils.etag import compute_etag


async def create_asset(
    db: AsyncSession,
    filename: str,
    mime_type: str,
    data: bytes,
    is_private: bool = False,
) -> Asset:
    asset_id = uuid.uuid4()
    storage_key = f"assets/{asset_id}/{filename}"
    etag = compute_etag(data)

    await storage_service.upload_file(storage_key, data, mime_type)

    asset = Asset(
        id=asset_id,
        object_storage_key=storage_key,
        filename=filename,
        mime_type=mime_type,
        size_bytes=len(data),
        etag=etag,
        is_private=is_private,
    )
    db.add(asset)
    await db.flush()
    await db.refresh(asset)
    return asset


async def get_asset(db: AsyncSession, asset_id: uuid.UUID) -> Asset | None:
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    return result.scalar_one_or_none()


async def get_version(db: AsyncSession, version_id: uuid.UUID) -> AssetVersion | None:
    result = await db.execute(select(AssetVersion).where(AssetVersion.id == version_id))
    return result.scalar_one_or_none()


async def publish_version(db: AsyncSession, asset: Asset) -> AssetVersion:
    version_id = uuid.uuid4()
    version_key = f"versions/{version_id}/{asset.filename}"

    await storage_service.copy_object(asset.object_storage_key, version_key)

    version = AssetVersion(
        id=version_id,
        asset_id=asset.id,
        object_storage_key=version_key,
        etag=asset.etag,
    )
    db.add(version)
    await db.flush()

    asset.current_version_id = version.id
    asset.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(asset)
    await db.refresh(version)
    return version
