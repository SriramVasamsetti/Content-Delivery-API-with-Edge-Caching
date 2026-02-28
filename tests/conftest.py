import os
import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.pool import NullPool

# ---- FORCE TEST ENV ----
os.environ["BYPASS_ORIGIN_CHECK"] = "true"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://postgres:postgres@postgres:5432/content_api"
os.environ["S3_ENDPOINT_URL"] = "http://minio:9000"

from app.database import get_db
from app.main import app
from app.models import Base

TEST_DATABASE_URL = os.environ["DATABASE_URL"]

# ---- CRITICAL FIX: Use NullPool to prevent connection reuse ----
engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

TestSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ---- Proper event loop handling ----
@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# ---- Clean database once per session ----
@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    yield

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# ---- Fresh DB session per test ----
@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()
        await session.close()


# ---- Override FastAPI dependency cleanly ----
@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:

    async def override_get_db():
        async with TestSessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()