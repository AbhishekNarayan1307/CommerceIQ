
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CustomerSegment(Base):
    __tablename__ = "customer_segments"

    __table_args__ = (
        UniqueConstraint(
            "dataset_id",
            "customer_id",
            name="uq_dataset_customer"
        ),
        Index(
            "ix_segments_dataset_label",
            "dataset_id",
            "segment_label"
        )
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False
    )

    customer_id: Mapped[str] = mapped_column(
        String(32), nullable=False
    )

    recency: Mapped[int] = mapped_column(Integer)
    frequency: Mapped[int] = mapped_column(Integer)

    monetary: Mapped[Decimal] = mapped_column(
        Numeric(14, 2)
    )

    segment_label: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    dataset = relationship(
        "Dataset",
        back_populates="segments"
    )


class ProductSummary(Base):
    __tablename__ = "product_summaries"

    __table_args__ = (
        UniqueConstraint(
            "dataset_id",
            "stock_code",
            name="uq_dataset_stock_code"
        ),
        Index(
            "ix_products_dataset_revenue",
            "dataset_id",
            "total_revenue"
        )
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False
    )

    stock_code: Mapped[str] = mapped_column(
        String(32), nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text
    )

    total_quantity: Mapped[int] = mapped_column(
        BigInteger
    )

    total_revenue: Mapped[Decimal] = mapped_column(
        Numeric(14, 2)
    )

    order_count: Mapped[int] = mapped_column(
        Integer, default=0
    )

    dataset = relationship(
        "Dataset",
        back_populates="product_summaries"
    )
