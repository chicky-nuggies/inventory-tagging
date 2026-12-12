from app.schemas import AppSchema


class ItemCard(AppSchema):
    name: str
    description: str
    seconds: int
    # Base64 JPEG data URL, so the card image travels in the JSON. No file storage.
    image: str


class CaptureResponse(AppSchema):
    items: list[ItemCard]
