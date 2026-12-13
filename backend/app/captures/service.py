import base64
import logging
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import instructor
import openai
from instructor.v2.core.errors import InstructorRetryException
from langfuse import Langfuse
from langfuse.media import LangfuseMedia
from pydantic import BaseModel, Field, ValidationInfo, field_validator
from sqlalchemy import column, func, literal_column, select, table
from sqlalchemy.ext.asyncio import AsyncSession

from app.captures.models import Capture, Item
from app.captures.schemas import (
    Category,
    CategoryCount,
    ItemCard,
    ItemSort,
    ItemUpdate,
)
from app.captures.search import build_match_query
from app.config import Settings

logger = logging.getLogger(__name__)

# A corrupt upload must not hang a worker thread forever.
FFPROBE_TIMEOUT_SECONDS = 10
FFMPEG_TIMEOUT_SECONDS = 60


class InvalidVideoError(Exception):
    """The upload is not a readable video, or it is too long. The router maps this to 422."""


class TaggingFailedError(Exception):
    """The model call failed. The router maps this to 502."""


class ClothingItem(BaseModel):
    name: str = Field(description="Short name, e.g. 'grey graphic T-shirt'")
    description: str = Field(
        description="Colour, pattern, text or print, collar, sleeves. This item only."
    )
    category: Category = Field(
        description="Category of the item: one of top, pants, outerwear, dress, "
        "footwear, socks, accessory, other"
    )
    best_frame_seconds: int = Field(
        description="Time of the single frame that shows this item most clearly"
    )

    @field_validator("best_frame_seconds")
    @classmethod
    def must_be_a_real_frame(cls, seconds: int, info: ValidationInfo) -> int:
        # If the model invents a time, Instructor sends the error back and asks again.
        frame_count = info.context["frame_count"]
        if not 0 <= seconds < frame_count:
            raise ValueError(f"best_frame_seconds must be between 0 and {frame_count - 1}")
        return seconds


class Wardrobe(BaseModel):
    items: list[ClothingItem]


def extract_frames(video_path: Path, max_seconds: int) -> list[bytes]:
    """One JPEG per second as bytes. The frame at second N is index N of the list."""
    duration = _probe_duration(video_path)
    if duration > max_seconds:
        raise InvalidVideoError(f"Video is longer than {max_seconds} seconds")

    with tempfile.TemporaryDirectory() as frames_dir:
        # One JPEG per second, 720px tall. The first frame is at 0s.
        try:
            subprocess.run(
                [
                    "ffmpeg",
                    # Before -i so it limits the decoder: each decoder thread holds its own
                    # frame buffers, and a 4K HEVC decode can exhaust a 512 MB server.
                    "-threads",
                    "1",
                    "-i",
                    str(video_path),
                    "-vf",
                    "fps=1,scale=-2:720",
                    f"{frames_dir}/frame_%03d.jpg",
                ],
                check=True,
                capture_output=True,
                timeout=FFMPEG_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired as exc:
            # The file may be fine, just heavy (long, or 4K). Say so the user knows what to change.
            logger.warning("ffmpeg timed out after %s seconds", FFMPEG_TIMEOUT_SECONDS)
            raise InvalidVideoError(
                "Processing this video took too long. Try a shorter video or a lower resolution."
            ) from exc
        except (OSError, subprocess.CalledProcessError) as exc:
            raise InvalidVideoError("Could not read the video file") from exc
        frame_paths = sorted(Path(frames_dir).glob("frame_*.jpg"))
        # Read the bytes now, while the temp directory still exists.
        frames = [path.read_bytes() for path in frame_paths]

    if not frames:
        raise InvalidVideoError("Could not read the video file")
    return frames


def _probe_duration(video_path: Path) -> float:
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(video_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=FFPROBE_TIMEOUT_SECONDS,
        )
        return float(result.stdout.strip())
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError) as exc:
        raise InvalidVideoError("Could not read the video file") from exc


PROMPT = (
    "These are frames from a video, one per second, each preceded by its timestamp. "
    "List every clothing item that is taken out and shown to the camera. "
    "For each item, give its name, a description, its category (a top, pants, outerwear, "
    "a dress, footwear, socks, an accessory, or other), and the timestamp of the one frame "
    "that shows it best. Describe each item on its own: do not mention other items, "
    "what it is worn with or layered over."
)


def _usage_details(completion: Any) -> dict[str, int]:
    """Token counts from the provider response, in Langfuse usage_details keys."""
    usage = getattr(completion, "usage", None)
    if usage is None:
        return {}
    prompt_tokens = getattr(usage, "prompt_tokens", None) or getattr(usage, "input_tokens", None)
    completion_tokens = getattr(usage, "completion_tokens", None) or getattr(
        usage, "output_tokens", None
    )
    total_tokens = getattr(usage, "total_tokens", None)
    details: dict[str, int] = {}
    if prompt_tokens is not None:
        details["input_tokens"] = prompt_tokens
    if completion_tokens is not None:
        details["output_tokens"] = completion_tokens
    if total_tokens is not None:
        details["total_tokens"] = total_tokens
    elif prompt_tokens is not None and completion_tokens is not None:
        details["total_tokens"] = prompt_tokens + completion_tokens
    return details


def identify_items(
    client: instructor.Instructor, frames: list[bytes], settings: Settings, langfuse: Langfuse
) -> Wardrobe:
    # Each image is labelled with its time so the model does not have to count frames.
    content: list[Any] = [PROMPT]
    # The same frames for the trace, as media Langfuse uploads and renders in the UI.
    # Input is set explicitly so no settings (API key) or raw request kwargs are traced.
    trace_content: list[Any] = [{"type": "text", "text": PROMPT}]
    for second, frame in enumerate(frames):
        content.append(f"t={second}s")
        data_url = "data:image/jpeg;base64," + base64.b64encode(frame).decode("utf-8")
        content.append(instructor.Image.from_base64(data_url))
        trace_content.append({"type": "text", "text": f"t={second}s"})
        trace_content.append(LangfuseMedia(content_bytes=frame, content_type="image/jpeg"))

    # Sent with every request so OpenRouter only uses the pinned provider.
    # require_parameters stops OpenRouter from silently dropping the structured-output settings.
    provider_routing = {
        "provider": {
            "order": [settings.openrouter_provider],
            "allow_fallbacks": False,
            "require_parameters": True,
        }
    }

    with langfuse.start_as_current_observation(
        as_type="generation",
        name="identify-clothing-items",
        model=settings.openrouter_model,
        input=[{"role": "user", "content": trace_content}],
        metadata={
            "frame_count": len(frames),
            "provider": settings.openrouter_provider,
            "max_retries": 2,
        },
    ) as generation:
        # Instructor owns the underlying OpenAI client (from_provider), so the
        # langfuse.openai drop-in cannot be used here; this generation carries
        # the model and the usage from the completion Instructor returns.
        # Instructor may retry internally: only the returned attempt is traced.
        try:
            wardrobe, completion = client.create_with_completion(
                response_model=Wardrobe,
                messages=[{"role": "user", "content": content}],
                context={"frame_count": len(frames)},
                max_retries=2,
                extra_body=provider_routing,
            )
        except (InstructorRetryException, openai.APIError) as exc:
            # A bad API key, a rate limit and exhausted validation retries all land
            # here. Log the cause (with traceback) so they stay distinguishable in
            # the server logs; the client only gets the generic message. Anything
            # else is a bug in our code and propagates as a 500 instead of a 502.
            # Raising inside the observation marks this generation as an error.
            logger.exception("Tagging model call failed")
            raise TaggingFailedError("The tagging model call failed") from exc
        generation.update(
            output=wardrobe.model_dump(mode="json"),
            usage_details=_usage_details(completion),
        )
    return wardrobe


async def save_capture(
    session: AsyncSession, items: list[ClothingItem], frames: list[bytes]
) -> Capture:
    """Insert one capture and all its items in a single transaction."""
    capture = Capture()
    session.add(capture)
    try:
        # One timestamp for both columns, so a fresh item's created_at == updated_at.
        now = datetime.now(UTC)
        for item in items:
            capture.items.append(
                Item(
                    name=item.name,
                    description=item.description,
                    category=item.category.value,
                    seconds=item.best_frame_seconds,
                    # Raw frame bytes, not the base64 string used in the response.
                    image=frames[item.best_frame_seconds],
                    created_at=now,
                    updated_at=now,
                )
            )
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    # Load capture.items now, while awaited: with no items nothing touched the
    # collection yet, so reading it later would lazy-load outside greenlet_spawn.
    await session.refresh(capture, ["items"])
    return capture


_ITEM_SEARCH = table("item_search", column("rowid"))
# BM25 column weights in index order (name, category, description). BM25 saturates
# term frequency, so these only order items that tie on the name-match tier below.
_BM25_WEIGHTS = (10.0, 2.0, 1.0)


def _matches(match_query: str):
    return literal_column("item_search").op("MATCH")(match_query)


async def list_saved_items(
    session: AsyncSession,
    category: Category | None = None,
    search: str | None = None,
    sort: ItemSort = ItemSort.newest,
    limit: int = 100,
    offset: int = 0,
) -> list[Item]:
    """Saved items with optional category/search filters, in SQL. The id breaks
    ties between same-timestamp rows, in the same direction as the sort."""
    match_query = build_match_query(search) if search else None
    if search and match_query is None:
        # Only punctuation: nothing to search for, so nothing matches.
        return []
    if sort is ItemSort.oldest:
        ordering = (Item.created_at.asc(), Item.id.asc())
    elif sort is ItemSort.name:
        ordering = (func.lower(Item.name).asc(), Item.id.asc())
    elif sort is ItemSort.relevance and match_query is not None:
        # Items whose name matches come first. BM25 alone gives a rare synonym more
        # weight than a common one, so "tee" in one description outranks "T-shirt"
        # in every T-shirt's name.
        name_matches = select(_ITEM_SEARCH.c.rowid).where(_matches(f"name : ({match_query})"))
        ordering = (
            Item.id.in_(name_matches).desc(),
            func.bm25(literal_column("item_search"), *_BM25_WEIGHTS),
            Item.id.desc(),
        )
    else:
        ordering = (Item.created_at.desc(), Item.id.desc())
    statement = select(Item).order_by(*ordering)
    if category is not None:
        statement = statement.where(Item.category == category.value)
    if match_query is not None:
        statement = statement.join(_ITEM_SEARCH, _ITEM_SEARCH.c.rowid == Item.id).where(
            _matches(match_query)
        )
    statement = statement.limit(limit).offset(offset)
    return list((await session.execute(statement)).scalars().all())


async def category_counts(session: AsyncSession) -> list[CategoryCount]:
    """How many saved items per category, including categories with none."""
    rows = (
        await session.execute(select(Item.category, func.count()).group_by(Item.category))
    ).all()
    counts = {Category(category): count for category, count in rows}
    return [CategoryCount(category=c, count=counts.get(c, 0)) for c in Category]


async def get_item(session: AsyncSession, item_id: int) -> Item | None:
    return await session.get(Item, item_id)


async def get_capture(session: AsyncSession, capture_id: int) -> Capture | None:
    return await session.get(Capture, capture_id)


async def update_item(session: AsyncSession, item: Item, update: ItemUpdate) -> Item:
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(item, field, value.value if isinstance(value, Category) else value)
    await session.commit()
    await session.refresh(item)
    return item


async def delete_item(session: AsyncSession, item: Item) -> None:
    await session.delete(item)
    await session.commit()


async def delete_capture(session: AsyncSession, capture: Capture) -> None:
    # The items go with it: DB-level cascade, plus delete-orphan on the relationship.
    await session.delete(capture)
    await session.commit()


def build_cards(items: list[Item]) -> list[ItemCard]:
    return [
        ItemCard(
            id=item.id,
            name=item.name,
            description=item.description,
            category=Category(item.category),
            seconds=item.seconds,
            image="data:image/jpeg;base64," + base64.b64encode(item.image).decode("utf-8"),
        )
        for item in items
    ]
