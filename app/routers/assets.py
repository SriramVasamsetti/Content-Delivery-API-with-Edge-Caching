import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query, UploadFile, File
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Asset
from app.schemas import (
    AccessTokenResponse,
    AssetResponse,
    PublishResponse,
    AssetVersionResponse,
)
from app.services import asset_service, cdn_service, token_service
from app.services.cache_utils import (
    IMMUTABLE_CACHE,
    MUTABLE_PUBLIC_CACHE,
    PRIVATE_CACHE,
    check_etag_match,
    get_cache_control,
)
from app.services.storage_service import download_file, stream_file
from app.utils.etag import compute_etag

router = APIRouter()


@router.post("/upload", status_code=201, response_model=AssetResponse)
async def upload_asset(
    file: UploadFile = File(...),
    is_private: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")

    mime_type = file.content_type or "application/octet-stream"
    filename = file.filename or "unnamed"

    asset = await asset_service.create_asset(
        db=db,
        filename=filename,
        mime_type=mime_type,
        data=data,
        is_private=is_private,
    )
    return asset


def _build_asset_headers(asset: Asset, is_immutable: bool = False) -> dict[str, str]:
    cache_control = get_cache_control(asset.is_private, is_immutable)
    last_modified = asset.updated_at.strftime("%a, %d %b %Y %H:%M:%S GMT")
    return {
        "ETag": asset.etag,
        "Last-Modified": last_modified,
        "Cache-Control": cache_control,
        "Content-Type": asset.mime_type,
        "Content-Length": str(asset.size_bytes),
    }


@router.get("/{asset_id}/download")
async def download_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    if_none_match: str | None = Header(default=None),
):
    asset = await asset_service.get_asset(db, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    if check_etag_match(if_none_match, asset.etag):
        return Response(
            status_code=304,
            headers={
                "ETag": asset.etag,
                "Cache-Control": get_cache_control(asset.is_private, False),
            },
        )

    headers = _build_asset_headers(asset)
    data = await download_file(asset.object_storage_key)
    return Response(content=data, status_code=200, headers=headers)


@router.head("/{asset_id}/download")
async def head_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    if_none_match: str | None = Header(default=None),
):
    asset = await asset_service.get_asset(db, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    if check_etag_match(if_none_match, asset.etag):
        return Response(
            status_code=304,
            headers={
                "ETag": asset.etag,
                "Cache-Control": get_cache_control(asset.is_private, False),
            },
        )

    headers = _build_asset_headers(asset)
    return Response(status_code=200, headers=headers)


@router.post("/{asset_id}/publish", response_model=PublishResponse)
async def publish_asset(
    asset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    asset = await asset_service.get_asset(db, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    version = await asset_service.publish_version(db, asset)

    purge_url = f"/assets/{asset_id}/download"
    await cdn_service.purge_cache(purge_url)

    return PublishResponse(
        asset=AssetResponse.model_validate(asset),
        version=AssetVersionResponse.model_validate(version),
    )


@router.get("/public/{version_id}")
async def get_public_version(
    version_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    if_none_match: str | None = Header(default=None),
):
    version = await asset_service.get_version(db, version_id)
    if version is None:
        raise HTTPException(status_code=404, detail="Version not found")

    if check_etag_match(if_none_match, version.etag):
        return Response(
            status_code=304,
            headers={"ETag": version.etag, "Cache-Control": IMMUTABLE_CACHE},
        )

    asset = await asset_service.get_asset(db, version.asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    data = await download_file(version.object_storage_key)
    last_modified = version.created_at.strftime("%a, %d %b %Y %H:%M:%S GMT")

    return Response(
        content=data,
        status_code=200,
        headers={
            "ETag": version.etag,
            "Last-Modified": last_modified,
            "Cache-Control": IMMUTABLE_CACHE,
            "Content-Type": asset.mime_type,
            "Content-Length": str(len(data)),
        },
    )


@router.post("/{asset_id}/token", response_model=AccessTokenResponse)
async def create_access_token(
    asset_id: uuid.UUID,
    expiry_minutes: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    asset = await asset_service.get_asset(db, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    access_token = await token_service.create_token(db, asset_id, expiry_minutes)
    return access_token


@router.get("/private/{token}")
async def get_private_asset(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    access_token = await token_service.validate_token(db, token)
    if access_token is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    asset = await asset_service.get_asset(db, access_token.asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    data = await download_file(asset.object_storage_key)
    last_modified = asset.updated_at.strftime("%a, %d %b %Y %H:%M:%S GMT")

    return Response(
        content=data,
        status_code=200,
        headers={
            "ETag": asset.etag,
            "Last-Modified": last_modified,
            "Cache-Control": PRIVATE_CACHE,
            "Content-Type": asset.mime_type,
            "Content-Length": str(len(data)),
        },
    )
