from datetime import datetime, timedelta, timezone

from app.schemas import AppSchema, UTCDatetime


class Stamp(AppSchema):
    at: UTCDatetime


def test_aware_datetime_serializes_as_utc_z():
    local = datetime(2026, 1, 1, 8, 0, tzinfo=timezone(timedelta(hours=8)))
    assert Stamp(at=local).model_dump(mode="json") == {"at": "2026-01-01T00:00:00Z"}


def test_naive_datetime_is_treated_as_utc():
    assert Stamp(at=datetime(2026, 1, 1)).model_dump(mode="json") == {"at": "2026-01-01T00:00:00Z"}
