import pytest
from httpx import AsyncClient

from app.services.cache_utils import IMMUTABLE_CACHE


@pytest.mark.asyncio
async def test_publish_creates_version(client: AsyncClient):
    file_content = b"version test content"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("ver.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    response = await client.post(f"/assets/{asset_id}/publish")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert data["version"]["asset_id"] == asset_id
    assert data["asset"]["current_version_id"] == data["version"]["id"]


@pytest.mark.asyncio
async def test_public_version_immutable_cache(client: AsyncClient):
    file_content = b"immutable cache test"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("imm.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    pub = await client.post(f"/assets/{asset_id}/publish")
    version_id = pub.json()["version"]["id"]

    response = await client.get(f"/assets/public/{version_id}")
    assert response.status_code == 200
    assert response.headers["cache-control"] == IMMUTABLE_CACHE
    assert response.content == file_content


@pytest.mark.asyncio
async def test_multiple_versions(client: AsyncClient):
    file_content = b"multi version content"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("multi.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    pub1 = await client.post(f"/assets/{asset_id}/publish")
    v1_id = pub1.json()["version"]["id"]

    pub2 = await client.post(f"/assets/{asset_id}/publish")
    v2_id = pub2.json()["version"]["id"]

    assert v1_id != v2_id
    assert pub2.json()["asset"]["current_version_id"] == v2_id

    r1 = await client.get(f"/assets/public/{v1_id}")
    assert r1.status_code == 200

    r2 = await client.get(f"/assets/public/{v2_id}")
    assert r2.status_code == 200


@pytest.mark.asyncio
async def test_public_version_304(client: AsyncClient):
    file_content = b"version 304 test"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("v304.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    pub = await client.post(f"/assets/{asset_id}/publish")
    version_id = pub.json()["version"]["id"]
    etag = pub.json()["version"]["etag"]

    response = await client.get(
        f"/assets/public/{version_id}",
        headers={"If-None-Match": etag},
    )
    assert response.status_code == 304
