import base64
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import instructor
from pydantic import BaseModel, Field, ValidationInfo, field_validator

from app.captures.schemas import ItemCard
from app.config import Settings


class InvalidVideoError(Exception):
    """The upload is not a readable video, or it is too long. The router maps this to 422."""


class TaggingFailedError(Exception):
    """The model call failed. The router maps this to 502."""


class ClothingItem(BaseModel):
    name: str = Field(description="Short name, e.g. 'grey graphic T-shirt'")
    description: str = Field(description="Colour, pattern, text or print, collar, sleeves")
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
                    "-i",
                    str(video_path),
                    "-vf",
                    "fps=1,scale=-2:720",
                    f"{frames_dir}/frame_%03d.jpg",
                ],
                check=True,
                capture_output=True,
            )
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
        )
        return float(result.stdout.strip())
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        raise InvalidVideoError("Could not read the video file") from exc


PROMPT = (
    "These are frames from a video, one per second, each preceded by its timestamp. "
    "List every clothing item that is taken out and shown to the camera. "
    "For each item, give its name, a description, and the timestamp of the one frame "
    "that shows it best."
)


def identify_items(
    client: instructor.Instructor, frames: list[bytes], settings: Settings
) -> Wardrobe:
    # Each image is labelled with its time so the model does not have to count frames.
    content: list[Any] = [PROMPT]
    for second, frame in enumerate(frames):
        content.append(f"t={second}s")
        data_url = "data:image/jpeg;base64," + base64.b64encode(frame).decode("utf-8")
        content.append(instructor.Image.from_base64(data_url))

    # Sent with every request so OpenRouter only uses the pinned provider.
    # require_parameters stops OpenRouter from silently dropping the structured-output settings.
    provider_routing = {
        "provider": {
            "order": [settings.openrouter_provider],
            "allow_fallbacks": False,
            "require_parameters": True,
        }
    }

    try:
        wardrobe, _completion = client.create_with_completion(
            response_model=Wardrobe,
            messages=[{"role": "user", "content": content}],
            context={"frame_count": len(frames)},
            max_retries=2,
            extra_body=provider_routing,
        )
    except Exception as exc:
        raise TaggingFailedError("The tagging model call failed") from exc
    return wardrobe


def build_cards(items: list[ClothingItem], frames: list[bytes]) -> list[ItemCard]:
    cards = []
    for item in items:
        frame = frames[item.best_frame_seconds]
        cards.append(
            ItemCard(
                name=item.name,
                description=item.description,
                seconds=item.best_frame_seconds,
                image="data:image/jpeg;base64," + base64.b64encode(frame).decode("utf-8"),
            )
        )
    return cards
