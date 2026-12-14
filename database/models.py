from datetime import datetime, date
from enum import Enum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass

class CleaningStatus(Enum):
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
        DateTime, default=datetime.now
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
        DateTime, default=datetime.now
    )



class CleaningTask(Base):
    __tablename__ = "cleaning_tasks"
    __table_args__ = (
        UniqueConstraint("cleaning_id", "name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cleaning_id: Mapped[int] = mapped_column(
        ForeignKey("cleanings.id")
    )
    name: Mapped[str] = mapped_column(String(100))
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )


class Participation(Base):
    __tablename__ = "participations"
    __table_args__ = (
        UniqueConstraint("cleaning_task_id", "member_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    cleaning_task_id: Mapped[int] = mapped_column(
        ForeignKey("cleaning_tasks.id")
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )