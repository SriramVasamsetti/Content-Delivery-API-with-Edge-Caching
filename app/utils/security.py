import os

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

BYPASS_ORIGIN_CHECK = os.getenv("BYPASS_ORIGIN_CHECK", "false").lower() == "true"

EXEMPT_PATHS = {"/health", "/docs", "/openapi.json", "/redoc"}


class OriginProtectionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if BYPASS_ORIGIN_CHECK:
            return await call_next(request)

        if request.url.path in EXEMPT_PATHS:
            return await call_next(request)

        cf_ip = request.headers.get("CF-Connecting-IP")
        if cf_ip is None:
            return JSONResponse(
                status_code=403,
                content={"detail": "Direct origin access is not allowed"},
            )

        return await call_next(request)
