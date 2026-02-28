import hashlib

import pytest
from httpx import AsyncClient

from app.utils.etag import compute_etag


@pytest.mark.asyncio
async def test_etag_generation():
    data = b"hello world test content"
    etag = compute_etag(data)
    expected = f'"{hashlib.sha256(data).hexdigest()}"'
    assert etag == expected


@pytest.mark.asyncio
async def test_etag_different_content():
    data1 = b"content one"
    data2 = b"content two"
    assert compute_etag(data1) != compute_etag(data2)


@pytest.mark.asyncio
async def test_upload_returns_201(client: AsyncClient):
    file_content = b"test file content for upload"
    response = await client.post(
        "/assets/upload",
        files={"file": ("test.txt", file_content, "text/plain")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "test.txt"
    assert data["mime_type"] == "text/plain"
    assert data["size_bytes"] == len(file_content)
    assert data["etag"] is not None
    assert data["is_private"] is False


@pytest.mark.asyncio
async def test_upload_private_asset(client: AsyncClient):
    file_content = b"private file content"
    response = await client.post(
        "/assets/upload?is_private=true",
        files={"file": ("secret.txt", file_content, "text/plain")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["is_private"] is True


@pytest.mark.asyncio
async def test_upload_etag_matches_sha256(client: AsyncClient):
    file_content = b"content for etag verification"
    response = await client.post(
        "/assets/upload",
        files={"file": ("etag_test.txt", file_content, "text/plain")},
    )
    assert response.status_code == 201
    data = response.json()
    expected_etag = compute_etag(file_content)
    assert data["etag"] == expected_etag
