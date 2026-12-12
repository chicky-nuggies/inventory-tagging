import shutil
import tempfile
from pathlib import Path
from typing import Annotated

import instructor
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.captures.dependencies import get_instructor_client
from app.captures.schemas import CaptureResponse
from app.captures.service import (
    InvalidVideoError,
    TaggingFailedError,
    build_cards,
    extract_frames,
    identify_items,
)
from app.config import Settings, get_settings

router = APIRouter(prefix="/captures", tags=["captures"])


# Plain `def`, not `async def`: ffmpeg and the model call block for ~30 seconds,
# and FastAPI runs a `def` route in a thread instead of on the event loop.
@router.post("", response_model=CaptureResponse, status_code=status.HTTP_200_OK)
def create_capture(
    video: Annotated[UploadFile, File()],
    instructor_client: Annotated[instructor.Instructor, Depends(get_instructor_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CaptureResponse:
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
        return CaptureResponse(items=build_cards(wardrobe.items, frames))
    except InvalidVideoError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except TaggingFailedError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    finally:
        if video_path is not None:
            video_path.unlink(missing_ok=True)
