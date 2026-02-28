import pytest
from httpx import AsyncClient

from app.services.cache_utils import MUTABLE_PUBLIC_CACHE


@pytest.mark.asyncio
async def test_download_returns_etag(client: AsyncClient):
    file_content = b"download etag test"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("dl.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]
    etag = upload.json()["etag"]

    response = await client.get(f"/assets/{asset_id}/download")
    assert response.status_code == 200
    assert response.headers["etag"] == etag
    assert response.headers["cache-control"] == MUTABLE_PUBLIC_CACHE
    assert "last-modified" in response.headers


@pytest.mark.asyncio
async def test_304_when_etag_matches(client: AsyncClient):
    file_content = b"conditional get content"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("cond.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]
    etag = upload.json()["etag"]

    response = await client.get(
        f"/assets/{asset_id}/download",
        headers={"If-None-Match": etag},
    )
    assert response.status_code == 304
    assert len(response.content) == 0


@pytest.mark.asyncio
async def test_200_when_etag_mismatch(client: AsyncClient):
    file_content = b"mismatch etag content"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("mis.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    response = await client.get(
        f"/assets/{asset_id}/download",
        headers={"If-None-Match": '"wrong-etag"'},
    )
    assert response.status_code == 200
    assert response.content == file_content


@pytest.mark.asyncio
async def test_head_returns_headers_no_body(client: AsyncClient):
    file_content = b"head request test"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("head.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]

    response = await client.head(f"/assets/{asset_id}/download")
    assert response.status_code == 200
    assert response.headers["etag"] == upload.json()["etag"]
    assert response.headers["content-type"] == "text/plain"


@pytest.mark.asyncio
async def test_head_304_when_etag_matches(client: AsyncClient):
    file_content = b"head 304 test"
    upload = await client.post(
        "/assets/upload",
        files={"file": ("h304.txt", file_content, "text/plain")},
    )
    asset_id = upload.json()["id"]
    etag = upload.json()["etag"]

    response = await client.head(
        f"/assets/{asset_id}/download",
        headers={"If-None-Match": etag},
    )
    assert response.status_code == 304
