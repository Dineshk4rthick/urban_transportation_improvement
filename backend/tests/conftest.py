"""
Shared test fixtures – async client, DB session, seeded auth tokens.
"""
import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import app
from app.core.database import get_db
from app.core.config import settings
from app.models.models import Base

# Use a separate test database (fallback to main if not set)
TEST_DB_URL = settings.DATABASE_URL.replace("/utsp", "/utsp_test") if "/utsp" in settings.DATABASE_URL else settings.DATABASE_URL

engine_test = create_async_engine(TEST_DB_URL, echo=False)
TestSession = async_sessionmaker(engine_test, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database():
    """Create all tables before tests, drop after."""
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine_test.dispose()


async def _override_get_db():
    async with TestSession() as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db


@pytest_asyncio.fixture
async def client():
    """Async HTTP client hitting the FastAPI app directly."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def db_session():
    """Raw async DB session for direct assertions."""
    async with TestSession() as session:
        yield session


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient):
    """Register a test operator and return Authorization headers."""
    # Register
    await client.post("/api/v1/auth/register", json={
        "username": "test_operator",
        "password": "testpass123",
        "role": "operator",
    })
    # Login
    resp = await client.post("/api/v1/auth/login", data={
        "username": "test_operator",
        "password": "testpass123",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
