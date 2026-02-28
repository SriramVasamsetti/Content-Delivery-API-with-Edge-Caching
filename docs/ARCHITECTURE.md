# Architecture

## System Overview

```
                         +------------------+
                         |     Clients      |
                         +--------+---------+
                                  |
                                  v
                     +------------+------------+
                     |    Cloudflare CDN        |
                     |  (Edge Cache Layer)      |
                     +------------+------------+
                                  |
                          CF-Connecting-IP
                                  |
                                  v
                     +------------+------------+
                     |    FastAPI Application   |
                     |  (Origin Server)         |
                     +-----+----------+--------+
                           |          |
                    +------+    +-----+------+
                    |           |            |
                    v           v            v
              +-----+---+ +----+----+ +-----+-----+
              |PostgreSQL| | MinIO   | | Cloudflare |
              |  (Meta)  | | (S3)    | | Purge API  |
              +----------+ +---------+ +-----------+
```

## Request Flow

### Public Mutable Asset Download

```
Client --> Cloudflare CDN
  |
  +--> Cache HIT? --> Return cached response (CF-Cache-Status: HIT)
  |
  +--> Cache MISS --> Forward to Origin
         |
         +--> FastAPI receives request
         +--> Check If-None-Match header
         |     |
         |     +--> ETag matches --> Return 304 Not Modified
         |     |
         |     +--> ETag mismatch --> Continue
         |
         +--> Query PostgreSQL for asset metadata
         +--> Stream file from MinIO/S3
         +--> Return 200 with ETag, Cache-Control, Last-Modified
         +--> CDN caches response (s-maxage=3600)
```

### Immutable Versioned Asset

```
Client --> CDN
  |
  +--> /assets/public/{version_id}
  +--> Cache-Control: public, max-age=31536000, immutable
  +--> CDN caches permanently (until explicit purge)
  +--> Near 100% cache hit ratio after first request
```

### Private Token Access

```
Client --> CDN (no caching)
  |
  +--> /assets/private/{token}
  +--> Cache-Control: private, no-store, no-cache, must-revalidate
  +--> Always hits origin
  +--> Validates token expiry
  +--> Returns file or 401
```

## Origin Shielding

The `OriginProtectionMiddleware` enforces that all requests (except `/health`, `/docs`, `/openapi.json`) must include a `CF-Connecting-IP` header. This header is automatically added by Cloudflare when proxying requests, ensuring that only traffic routed through the CDN reaches the origin.

Direct access to the origin server is rejected with a `403 Forbidden` response. This prevents:

1. Bypassing CDN cache to overload the origin
2. Direct IP access that would skip WAF/DDoS protection
3. Cache poisoning attacks targeting the origin directly

For local development, set `BYPASS_ORIGIN_CHECK=true` to disable this check.

## Caching Strategy

| Asset Type | Cache-Control | CDN Behavior |
|---|---|---|
| Immutable version | `public, max-age=31536000, immutable` | Cached indefinitely |
| Mutable public | `public, s-maxage=3600, max-age=60` | CDN caches 1hr, browser 1min |
| Private | `private, no-store, no-cache, must-revalidate` | Never cached |

## ETag Implementation

ETags are computed as SHA-256 hashes of the file content, formatted as strong ETags (`"<hash>"`). This provides:

- Content-addressable integrity verification
- Efficient conditional GET support (If-None-Match)
- Consistent behavior across CDN edge nodes

## Version Publishing

When an asset is published:

1. Current file is copied to a new versioned S3 key
2. A new `AssetVersion` record is created in PostgreSQL
3. The asset's `current_version_id` is updated
4. A CDN purge request is sent for the mutable endpoint
5. The immutable version URL remains permanently cacheable

This ensures mutable URLs always serve fresh content after a publish while versioned URLs remain maximally cached.
