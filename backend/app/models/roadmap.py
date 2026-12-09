"""
RoadmapItem ORM model — personalised learning roadmap for each candidate.
"""
from sqlalchemy import String, Text, Integer, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
import enum
from app.models.base import Base, TimestampMixin


class RoadmapPriority(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RoadmapStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class RoadmapItem(Base, TimestampMixin):
    __tablename__ = "roadmap_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[RoadmapPriority] = mapped_column(
        SAEnum(RoadmapPriority), nullable=False, default=RoadmapPriority.MEDIUM
    )
    status: Mapped[RoadmapStatus] = mapped_column(
        SAEnum(RoadmapStatus), nullable=False, default=RoadmapStatus.PENDING
    )
    source: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # JSON-encoded lists
    learning_objectives: Mapped[str | None] = mapped_column(Text, nullable=True)
    practice_questions: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
