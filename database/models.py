from datetime import datetime, date
from sqlalchemy import Enum as SQLAlchemyEnum
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass

class CleaningStatus(Enum):
    """Enum for cleaning process statuses"""
    OPEN = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Member(Base):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(unique=True)
    first_name: Mapped[str | None] = mapped_column(String)
    last_name: Mapped[str | None] = mapped_column(String)
    username: Mapped[str | None] = mapped_column(String)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now
    )


class Cleaning(Base):
    __tablename__ = "cleanings"

    id: Mapped[int] = mapped_column(primary_key=True)
    start_date: Mapped[date]
    end_date: Mapped[date]

    status: Mapped[CleaningStatus] = mapped_column(
        SQLAlchemyEnum(
            CleaningStatus,
            native_enum=False,
            values_callable=lambda enum: [e.value for e in enum],
        ),
        default=CleaningStatus.OPEN,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
    )


class Participation(Base):
    __tablename__ = "participations"

    __table_args__ = (
        UniqueConstraint("cleaning_id", "member_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cleaning_id: Mapped[int] = mapped_column(
        ForeignKey("cleanings.id")
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now
    )

    def __str__(self):
        return f"Participation(cleaning_id={self.cleaning_id}, member_id={self.member_id})"