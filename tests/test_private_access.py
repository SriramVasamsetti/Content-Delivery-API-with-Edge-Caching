import pytest
from httpx import AsyncClient

from app.services.cache_utils import PRIVATE_CACHE


@pytest.mark.asyncio
async def test_private_access_with_valid_token(client: AsyncClient):
    file_content = b"private content for token access"
    upload = await client.post(
        "/assets/upload?is_private=true",
        files={"file": ("priv.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    token_resp = await client.post(f"/assets/{asset_id}/token")
    assert token_resp.status_code == 200
    token = token_resp.json()["token"]

    response = await client.get(f"/assets/private/{token}")
    assert response.status_code == 200
    assert response.content == file_content
    assert response.headers["cache-control"] == PRIVATE_CACHE


@pytest.mark.asyncio
async def test_private_access_with_invalid_token(client: AsyncClient):
    response = await client.get("/assets/private/invalid-token-value")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_private_access_with_expired_token(client: AsyncClient):
    file_content = b"expiry test content"
    upload = await client.post(
        "/assets/upload?is_private=true",
        files={"file": ("exp.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    token_resp = await client.post(f"/assets/{asset_id}/token?expiry_minutes=0")
    assert token_resp.status_code == 200
    token = token_resp.json()["token"]

    response = await client.get(f"/assets/private/{token}")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_token_creation_returns_expiry(client: AsyncClient):
    file_content = b"token metadata test"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("tok.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    token_resp = await client.post(f"/assets/{asset_id}/token?expiry_minutes=10")
    assert token_resp.status_code == 200
    data = token_resp.json()
    assert "token" in data
    assert "expires_at" in data
    assert data["asset_id"] == asset_id
