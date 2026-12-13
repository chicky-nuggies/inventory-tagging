import shutil
import tempfile
from pathlib import Path
from typing import Annotated

import instructor
from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from langfuse import Langfuse, propagate_attributes
from sqlalchemy.ext.asyncio import AsyncSession

from app.captures.dependencies import get_instructor_client
from app.captures.models import Capture, Item
from app.captures.schemas import (
    CaptureResponse,
    Category,
    CategoryCount,
    ItemSort,
    ItemSummary,
    ItemUpdate,
)
from app.captures.service import (
    PROMPT,
    InvalidVideoError,
    TaggingFailedError,
    Wardrobe,
    build_cards,
    category_counts,
    delete_capture,
    delete_item,
    extract_frames,
    get_capture,
    get_item,
    identify_items,
    list_saved_items,
    save_capture,
    update_item,
)
from app.config import Settings, get_settings
from app.dependencies import get_db, get_langfuse_client

router = APIRouter(prefix="/captures", tags=["captures"])


def _analyze_upload(
    video: UploadFile,
    instructor_client: instructor.Instructor,
    settings: Settings,
    langfuse: Langfuse,
) -> tuple[Wardrobe, list[bytes]]:
    """The blocking part of an upload: temp file, ffmpeg and the model call.

    One Langfuse trace per upload: this root span, an extract-frames span and
    the identify-clothing-items generation. Input/output are set explicitly to
    counts and the identified items, not the uploaded file or API settings.
    """
    suffix = Path(video.filename or "video").suffix or ".mp4"
    video_path: Path | None = None
    try:
        # Inside the try so a failed copy (e.g. the client disconnects) still
        # deletes the temp file in the finally below.
        with (
            langfuse.start_as_current_observation(
                as_type="span",
                name="tag-clothing-items",
                input={"source": "video_upload", "extension": suffix},
                metadata={
                    "model": settings.openrouter_model,
                    "provider": settings.openrouter_provider,
                    "max_video_seconds": settings.max_video_seconds,
                },
            ) as root_span,
            propagate_attributes(tags=["inventory-tagging", "captures"]),
        ):
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                video_path = Path(tmp.name)
                shutil.copyfileobj(video.file, tmp)
            with langfuse.start_as_current_observation(
                as_type="span", name="extract-frames", input={"extension": suffix}
            ) as extract_span:
                frames = extract_frames(video_path, settings.max_video_seconds)
                extract_span.update(output={"frame_count": len(frames)})
            # Trace-level input is the root span's, so make it self-contained.
            root_span.update(
                input={
                    "source": "video_upload",
                    "extension": suffix,
                    "frame_count": len(frames),
                    "prompt": PROMPT,
                }
            )
            wardrobe = identify_items(instructor_client, frames, settings, langfuse)
            root_span.update(output=wardrobe.model_dump(mode="json"))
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
    langfuse_client: Annotated[Langfuse, Depends(get_langfuse_client)],
) -> CaptureResponse:
    try:
        wardrobe, frames = await run_in_threadpool(
            _analyze_upload, video, instructor_client, settings, langfuse_client
        )
    except InvalidVideoError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except TaggingFailedError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    capture = await save_capture(session, wardrobe.items, frames)
    return CaptureResponse(items=build_cards(capture.items))


async def _item_or_404(session: AsyncSession, item_id: int) -> Item:
    item = await get_item(session, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return item


async def _capture_or_404(session: AsyncSession, capture_id: int) -> Capture:
    capture = await get_capture(session, capture_id)
    if capture is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Capture not found")
    return capture


@router.get("/items", response_model=list[ItemSummary], status_code=status.HTTP_200_OK)
async def list_items(
    session: Annotated[AsyncSession, Depends(get_db)],
    category: Category | None = None,
    search: str | None = None,
    sort: ItemSort = ItemSort.newest,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ItemSummary]:
    items = await list_saved_items(session, category, search, sort, limit, offset)
    return [ItemSummary.model_validate(item) for item in items]


# Declared before /items/{item_id} so "counts" is not read as an item id.
@router.get("/items/counts", response_model=list[CategoryCount], status_code=status.HTTP_200_OK)
async def list_category_counts(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> list[CategoryCount]:
    return await category_counts(session)


@router.get(
    "/items/{item_id}/image",
    status_code=status.HTTP_200_OK,
    responses={200: {"content": {"image/jpeg": {}}}},
)
async def get_item_image(
    item_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    item = await _item_or_404(session, item_id)
    # Images never change in v1 (no image replacement), so they can be cached forever.
    return Response(
        content=item.image,
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


@router.patch("/items/{item_id}", response_model=ItemSummary, status_code=status.HTTP_200_OK)
async def update_saved_item(
    item_id: int,
    update: ItemUpdate,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ItemSummary:
    item = await _item_or_404(session, item_id)
    return ItemSummary.model_validate(await update_item(session, item, update))


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_item(
    item_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    await delete_item(session, await _item_or_404(session, item_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/{capture_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_capture(
    capture_id: int,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> Response:
    await delete_capture(session, await _capture_or_404(session, capture_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
