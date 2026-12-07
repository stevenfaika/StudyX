"""Shared declarative base and timestamp mixins used by every ORM model."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Single declarative base class used by all StudyX ORM models."""

    # Use snake_case table names automatically (SQLAlchemy 2.0 provides
    # naming convention defaults here if needed).
    pass


class TimestampMixin:
    """Mixin that adds `created_at` and optional `updated_at` columns."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class TimestampUpdateMixin(TimestampMixin):
    """Like TimestampMixin but also adds an on-update timestamp."""

    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True,
    )
