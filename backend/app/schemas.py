from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer


def _to_utc_iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


# Use this type for every datetime field in an API schema. It serializes as UTC ISO 8601 with Z.
# A wildcard field_serializer on the base model would do the same, but it erases the field
# types in the OpenAPI schema and the generated TypeScript types.
UTCDatetime = Annotated[datetime, PlainSerializer(_to_utc_iso, return_type=str, when_used="json")]


class AppSchema(BaseModel):
    """Base for every API schema."""

    model_config = ConfigDict(from_attributes=True)
