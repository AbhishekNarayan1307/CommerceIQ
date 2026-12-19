
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(primary_key=True)

    filename: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    file_path: Mapped[str] = mapped_column(
        String(500), nullable=False
    )

    raw_rows: Mapped[int] = mapped_column(
        Integer, default=0
    )

    clean_rows: Mapped[int] = mapped_column(
        Integer, default=0
    )

    gross_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=0
    )

    status: Mapped[str] = mapped_column(
        String(30), default="processed"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    segments = relationship(
        "CustomerSegment",
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    product_summaries = relationship(
        "ProductSummary",
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    chat_logs = relationship(
        "ChatLog",
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True
    )