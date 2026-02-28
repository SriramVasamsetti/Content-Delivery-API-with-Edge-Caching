from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers.assets import router as assets_router
from app.utils.security import OriginProtectionMiddleware


@asynccontextmanager
async def lifespan(application: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="High-Performance Content Delivery API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(OriginProtectionMiddleware)
app.include_router(assets_router, prefix="/assets", tags=["assets"])


@app.get("/health")
async def health_check():
    return {"status": "ok"}
