import httpx

from app.config import get_settings

settings = get_settings()

CLOUDFLARE_PURGE_URL = "https://api.cloudflare.com/client/v4/zones/{zone_id}/purge_cache"


async def purge_cache(url: str) -> dict:
    if not settings.cloudflare_zone_id or not settings.cloudflare_api_token:
        return {"success": False, "message": "Cloudflare credentials not configured"}

    endpoint = CLOUDFLARE_PURGE_URL.format(zone_id=settings.cloudflare_zone_id)
    headers = {
        "Authorization": f"Bearer {settings.cloudflare_api_token}",
        "Content-Type": "application/json",
    }
    payload = {"files": [url]}

    async with httpx.AsyncClient() as client:
        response = await client.post(endpoint, json=payload, headers=headers, timeout=10.0)
        return response.json()


async def purge_multiple(urls: list[str]) -> dict:
    if not settings.cloudflare_zone_id or not settings.cloudflare_api_token:
        return {"success": False, "message": "Cloudflare credentials not configured"}

    endpoint = CLOUDFLARE_PURGE_URL.format(zone_id=settings.cloudflare_zone_id)
    headers = {
        "Authorization": f"Bearer {settings.cloudflare_api_token}",
        "Content-Type": "application/json",
    }
    payload = {"files": urls}

    async with httpx.AsyncClient() as client:
        response = await client.post(endpoint, json=payload, headers=headers, timeout=10.0)
        return response.json()
