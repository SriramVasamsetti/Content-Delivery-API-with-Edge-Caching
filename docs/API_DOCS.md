# API Documentation

Base URL: `http://localhost:8000`

## Endpoints

---

### POST /assets/upload

Upload a new asset.

**Request:**
- Content-Type: `multipart/form-data`
- Body: `file` (binary)
- Query: `is_private` (bool, default: false)

**Example:**
```bash
curl -X POST http://localhost:8000/assets/upload \
  -H "CF-Connecting-IP: 1.2.3.4" \
  -F "file=@image.png" \
  -F "is_private=false"
```

**Response (201):**
```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "filename": "image.png",
  "mime_type": "image/png",
  "size_bytes": 45678,
  "etag": "\"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"",
  "is_private": false,
  "current_version_id": null,
  "created_at": "2026-01-15T10:30:00Z",
  "updated_at": "2026-01-15T10:30:00Z"
}
```

---

### GET /assets/{id}/download

Download an asset with conditional request support.

**Headers:**
- `If-None-Match` (optional): ETag for conditional GET

**Example:**
```bash
# First request
curl -v http://localhost:8000/assets/{id}/download \
  -H "CF-Connecting-IP: 1.2.3.4"

# Conditional request
curl -v http://localhost:8000/assets/{id}/download \
  -H "CF-Connecting-IP: 1.2.3.4" \
  -H 'If-None-Match: "e3b0c44..."'
```

**Response (200):**
- Body: file binary
- Headers:
  - `ETag: "<sha256>"`
  - `Last-Modified: Thu, 15 Jan 2026 10:30:00 GMT`
  - `Cache-Control: public, s-maxage=3600, max-age=60`
  - `Content-Type: image/png`
  - `Content-Length: 45678`

**Response (304):** Empty body when `If-None-Match` matches.

---

### HEAD /assets/{id}/download

Same as GET but returns headers only (no body).

**Example:**
```bash
curl -I http://localhost:8000/assets/{id}/download \
  -H "CF-Connecting-IP: 1.2.3.4"
```

---

### POST /assets/{id}/publish

Create an immutable version snapshot and trigger CDN purge.

**Example:**
```bash
curl -X POST http://localhost:8000/assets/{id}/publish \
  -H "CF-Connecting-IP: 1.2.3.4"
```

**Response (200):**
```json
{
  "asset": {
    "id": "a1b2c3d4-...",
    "filename": "image.png",
    "current_version_id": "v1v2v3v4-...",
    "..."
  },
  "version": {
    "id": "v1v2v3v4-...",
    "asset_id": "a1b2c3d4-...",
    "object_storage_key": "versions/v1v2v3v4-.../image.png",
    "etag": "\"e3b0c44...\"",
    "created_at": "2026-01-15T10:35:00Z"
  }
}
```

---

### GET /assets/public/{version_id}

Serve an immutable versioned asset with maximum cacheability.

**Example:**
```bash
curl http://localhost:8000/assets/public/{version_id} \
  -H "CF-Connecting-IP: 1.2.3.4"
```

**Response Headers:**
- `Cache-Control: public, max-age=31536000, immutable`
- `ETag: "<sha256>"`
- `Last-Modified: ...`

---

### POST /assets/{id}/token

Generate a time-limited access token for private assets.

**Query:** `expiry_minutes` (int, optional, default: 5)

**Example:**
```bash
curl -X POST "http://localhost:8000/assets/{id}/token?expiry_minutes=10" \
  -H "CF-Connecting-IP: 1.2.3.4"
```

**Response (200):**
```json
{
  "token": "abc123def456...",
  "asset_id": "a1b2c3d4-...",
  "expires_at": "2026-01-15T10:40:00Z",
  "created_at": "2026-01-15T10:35:00Z"
}
```

---

### GET /assets/private/{token}

Access a private asset using a valid token.

**Example:**
```bash
curl http://localhost:8000/assets/private/{token} \
  -H "CF-Connecting-IP: 1.2.3.4"
```

**Response (200):**
- Body: file binary
- `Cache-Control: private, no-store, no-cache, must-revalidate`

**Response (401):**
```json
{
  "detail": "Invalid or expired token"
}
```

---

## Cache Header Summary

| Endpoint | Cache-Control |
|---|---|
| `GET /assets/{id}/download` | `public, s-maxage=3600, max-age=60` |
| `GET /assets/public/{version_id}` | `public, max-age=31536000, immutable` |
| `GET /assets/private/{token}` | `private, no-store, no-cache, must-revalidate` |
