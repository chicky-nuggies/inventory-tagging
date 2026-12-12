import shutil
import tempfile
from pathlib import Path
from typing import Annotated

import instructor
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession

from app.captures.dependencies import get_instructor_client
from app.captures.schemas import CaptureResponse, Category, ItemCard
from app.captures.service import (
    InvalidVideoError,
    TaggingFailedError,
    Wardrobe,
    build_cards,
    extract_frames,
    identify_items,
    list_saved_items,
    save_capture,
)
from app.config import Settings, get_settings
from app.dependencies import get_db

router = APIRouter(prefix="/captures", tags=["captures"])


def _analyze_upload(
    video: UploadFile, instructor_client: instructor.Instructor, settings: Settings
) -> tuple[Wardrobe, list[bytes]]:
    """The blocking part of an upload: temp file, ffmpeg and the model call."""
    suffix = Path(video.filename or "video").suffix or ".mp4"
    video_path: Path | None = None
    try:
        # Inside the try so a failed copy (e.g. the client disconnects) still
        # deletes the temp file in the finally below.
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            video_path = Path(tmp.name)
            shutil.copyfileobj(video.file, tmp)
        frames = extract_frames(video_path, settings.max_video_seconds)
        wardrobe = identify_items(instructor_client, frames, settings)
        return wardrobe, frames
    finally:
        if video_path is not None:
            video_path.unlink(missing_ok=True)


# `async def` so the async session can be used, but the blocking analysis runs
# in a threadpool via run_in_threadpool, never on the event loop.
@router.post("", response_model=CaptureResponse, status_code=status.HTTP_200_OK)
async def create_capture(
    video: Annotated[UploadFile, File()],
    instructor_client: Annotated[instructor.Instructor, Depends(get_instructor_client)],
    settings: Annotated[Settings, Depends(get_settings)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CaptureResponse:
    try:
        wardrobe, frames = await run_in_threadpool(
            _analyze_upload, video, instructor_client, settings
        )
    except InvalidVideoError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except TaggingFailedError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    capture = await save_capture(session, wardrobe.items, frames)
    return CaptureResponse(items=build_cards(capture.items))


@router.get("/items", response_model=list[ItemCard], status_code=status.HTTP_200_OK)
async def list_items(
    session: Annotated[AsyncSession, Depends(get_db)],
    category: Category | None = None,
) -> list[ItemCard]:
    return build_cards(await list_saved_items(session, category))
