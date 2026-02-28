import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import AccessToken

settings = get_settings()


async def create_token(
    db: AsyncSession,
    asset_id: uuid.UUID,
    expiry_minutes: int | None = None,
) -> AccessToken:
    if expiry_minutes is None:
        expiry_minutes = settings.token_expiry_minutes

    token_value = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)

    access_token = AccessToken(
        token=token_value,
        asset_id=asset_id,
        expires_at=expires_at,
    )
    db.add(access_token)
    await db.flush()
    await db.refresh(access_token)
    return access_token


async def validate_token(db: AsyncSession, token: str) -> AccessToken | None:
    result = await db.execute(select(AccessToken).where(AccessToken.token == token))
    access_token = result.scalar_one_or_none()
    if access_token is None:
        return None
    if access_token.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        return None
    return access_token
