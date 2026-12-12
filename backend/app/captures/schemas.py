from enum import StrEnum

from app.schemas import AppSchema


class Category(StrEnum):
    top = "top"
    pants = "pants"
    outerwear = "outerwear"
    dress = "dress"
    footwear = "footwear"
    socks = "socks"
    accessory = "accessory"
    other = "other"


class ItemCard(AppSchema):
    id: int
    name: str
    description: str
    category: Category
    seconds: int
    # Base64 JPEG data URL, so the card image travels in the JSON. No file storage.
    image: str


class CaptureResponse(AppSchema):
    items: list[ItemCard]
