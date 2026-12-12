from typing import Annotated, Literal

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.schemas import AppSchema

router = APIRouter(prefix="/health", tags=["health"])


class HealthResponse(AppSchema):
    status: Literal["ok"]


@router.get("", response_model=HealthResponse, status_code=status.HTTP_200_OK)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/db", response_model=HealthResponse, status_code=status.HTTP_200_OK)
async def health_db(db: Annotated[AsyncSession, Depends(get_db)]) -> HealthResponse:
    await db.execute(text("SELECT 1"))
    return HealthResponse(status="ok")
