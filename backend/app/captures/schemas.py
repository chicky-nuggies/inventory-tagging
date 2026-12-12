from enum import StrEnum

from pydantic import field_validator

from app.schemas import AppSchema, UTCDatetime


class Category(StrEnum):
    top = "top"
    pants = "pants"
    outerwear = "outerwear"
    dress = "dress"
    footwear = "footwear"
    socks = "socks"
    accessory = "accessory"
    other = "other"


class ItemSort(StrEnum):
    newest = "newest"
    oldest = "oldest"
    name = "name"


class ItemCard(AppSchema):
    id: int
    name: str
    description: str
    category: Category
    seconds: int
    # Base64 JPEG data URL, so the card image travels in the JSON. No file storage.
    image: str


class ItemSummary(AppSchema):
    """An inventory item without its image bytes; the image has its own endpoint."""

    id: int
    capture_id: int
    name: str
    description: str
    category: Category
    seconds: int
    created_at: UTCDatetime
    updated_at: UTCDatetime


class CategoryCount(AppSchema):
    category: Category
    count: int


class ItemUpdate(AppSchema):
    name: str | None = None
    description: str | None = None
    category: Category | None = None

    @field_validator("name", "description")
    @classmethod
    def must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped


class CaptureResponse(AppSchema):
    items: list[ItemCard]
