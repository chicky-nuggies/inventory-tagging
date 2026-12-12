from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.captures import models as captures_models  # noqa: F401  (so create_all sees the tables)
from app.captures.router import router as captures_router
from app.config import Settings, get_settings
from app.database import Base, create_engine, create_sessionmaker
from app.health.router import router as health_router
from app.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(settings.log_level)
        engine = create_engine(settings.database_url)
        app.state.sessionmaker = create_sessionmaker(engine)
        # No migrations yet. Tables come from the models.
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield
        await engine.dispose()

    app = FastAPI(title="Inventory Tagging", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router)
    app.include_router(captures_router)
    return app


app = create_app()
