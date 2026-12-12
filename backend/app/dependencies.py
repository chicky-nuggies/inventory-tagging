from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings

__all__ = ["get_db", "get_settings"]


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """One session per request. The sessionmaker is created once in the lifespan."""
    async with request.app.state.sessionmaker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
