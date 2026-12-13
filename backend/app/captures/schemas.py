from enum import StrEnum

from pydantic import field_validator

from app.schemas import AppSchema, UTCDatetime


class ItemSort(StrEnum):
    # Best search match first; newest first when there is no search.
    relevance = "relevance"
    newest = "newest"
    oldest = "oldest"
    name = "name"


class ItemCard(AppSchema):
    id: int
    name: str
    description: str
    seconds: int
    # Base64 JPEG data URL, so the card image travels in the JSON. No file storage.
    image: str


class ItemSummary(AppSchema):
    """An inventory item without its image bytes; the image has its own endpoint."""

    id: int
    capture_id: int
    name: str
    description: str
    seconds: int
    created_at: UTCDatetime
    updated_at: UTCDatetime


class ItemUpdate(AppSchema):
    name: str | None = None
    description: str | None = None

    @field_validator("name", "description")
    @classmethod
    def must_not_be_blank(cls, value: str | None) -> str | None:
        # An explicit null is invalid input, like a blank string; an omitted field
        # never reaches this validator.
        if value is None:
            raise ValueError("must not be null")
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class CaptureResponse(AppSchema):
    items: list[ItemCard]
