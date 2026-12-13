from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings, get_settings
from app.main import create_app


def make_test_settings(tmp_path, **overrides) -> Settings:
    """Settings for one test: a temp database and nothing from the developer's machine.

    Without this, real Langfuse keys in backend/.env or the shell turn tracing on,
    so tests send traces and block in langfuse_client.shutdown() at teardown.
    """
    values = {
        "database_url": f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
        "langfuse_public_key": "",
        "langfuse_secret_key": "",
        **overrides,
    }
    return Settings(_env_file=None, **values)


@pytest.fixture
async def client(tmp_path) -> AsyncIterator[AsyncClient]:
    settings = make_test_settings(tmp_path)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            yield c
