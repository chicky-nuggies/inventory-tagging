from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Capture(Base):
    __tablename__ = "capture"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    items: Mapped[list["Item"]] = relationship(
        back_populates="capture", cascade="all, delete-orphan", order_by="Item.id"
    )


class Item(Base):
    __tablename__ = "item"

    id: Mapped[int] = mapped_column(primary_key=True)
    capture_id: Mapped[int] = mapped_column(
        ForeignKey("capture.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str]
    description: Mapped[str]
    # Category.value as a plain string, so a new category needs no schema change.
    category: Mapped[str]
    seconds: Mapped[int]
    # Raw JPEG bytes of the best frame, not base64 (avoids the 33% overhead).
    image: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
    capture: Mapped[Capture] = relationship(back_populates="items")
