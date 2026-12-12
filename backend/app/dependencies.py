from collections.abc import AsyncIterator

from fastapi import Request
from langfuse import Langfuse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings

__all__ = ["get_db", "get_langfuse_client", "get_settings"]


def get_langfuse_client(request: Request) -> Langfuse:
    """The Langfuse client created once in the lifespan. Disabled when unconfigured."""
    return request.app.state.langfuse


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """One session per request. The sessionmaker is created once in the lifespan."""
    async with request.app.state.sessionmaker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
