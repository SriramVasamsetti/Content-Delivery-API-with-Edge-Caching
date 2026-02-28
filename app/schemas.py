from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AssetResponse(BaseModel):
    id: UUID
    filename: str
    mime_type: str
    size_bytes: int
    etag: str
    is_private: bool
    current_version_id: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssetVersionResponse(BaseModel):
    id: UUID
    asset_id: UUID
    object_storage_key: str
    etag: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AccessTokenResponse(BaseModel):
    token: str
    asset_id: UUID
    expires_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class PublishResponse(BaseModel):
    asset: AssetResponse
    version: AssetVersionResponse


class ErrorResponse(BaseModel):
    detail: str
