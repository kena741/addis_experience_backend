import os
import tempfile
from pathlib import Path

_DB = Path(tempfile.mkdtemp()) / "test.db"
os.environ["ENVIRONMENT"] = "development"
# Set TEST_DATABASE_URL to a throwaway Postgres database to test against Postgres.
os.environ["DEVELOPMENT_DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite+aiosqlite:///{_DB}")
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256-signing"
os.environ["ALLOW_DEV_WALLET_TOPUP"] = "true"
os.environ["PLATFORM_COMMISSION_PERCENT"] = "10"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.main import app  # noqa: E402
from app.persistence.sqlalchemy.connection import async_engine  # noqa: E402
from app.persistence.sqlalchemy.map_registry import MapperRegistry  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
async def _schema():
    async with async_engine.begin() as conn:
        await conn.run_sync(MapperRegistry.metadata.drop_all)
        await conn.run_sync(MapperRegistry.metadata.create_all)
    yield
    await async_engine.dispose()


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
