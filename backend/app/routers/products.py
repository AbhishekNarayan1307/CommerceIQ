
from decimal import Decimal
from pathlib import Path

import pandas as pd

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Dataset, ProductSummary
from app.schemas.products import TopProductsResponse

router = APIRouter(tags=["Products"])


def get_best_description(values):
    descriptions = (
        values.dropna()
        .astype(str)
        .str.strip()
    )

    descriptions = descriptions[descriptions != ""]

    if descriptions.empty:
        return None

    return descriptions.value_counts().index[0]


@router.get(
    "/products/top",
    response_model=TopProductsResponse
)
def get_top_products(
    dataset_id: int = Query(..., gt=0),
    limit: int = Query(default=5, ge=1, le=100),
    db: Session = Depends(get_db)
):
    # 1. Retrieve dataset metadata
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    file_path = Path(dataset.file_path)

    # 2. Check whether the product summaries already exist
    existing_count = (
        db.query(ProductSummary)
        .filter(ProductSummary.dataset_id == dataset_id)
        .count()
    )

    # 3. Calculate summaries only when they are not stored
    if existing_count == 0:

        if not file_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Processed dataset file not found"
            )

        try:
            # Load required columns from Parquet
            df = pd.read_parquet(
                file_path,
                columns=[
                    "StockCode",
                    "Description",
                    "InvoiceNo",
                    "Quantity",
                    "TotalPrice"
                ]
            )

            # Clean aggregation fields
            df["StockCode"] = (
                df["StockCode"]
                .astype("string")
                .str.strip()
            )

            df["InvoiceNo"] = (
                df["InvoiceNo"].astype("string")
            )

            df["Quantity"] = pd.to_numeric(
                df["Quantity"],
                errors="coerce"
            )

            df["TotalPrice"] = pd.to_numeric(
                df["TotalPrice"],
                errors="coerce"
            )

            df = df.dropna(
                subset=[
                    "StockCode",
                    "InvoiceNo",
                    "Quantity",
                    "TotalPrice"
                ]
            )

            # Keep valid positive sales
            df = df[
                (df["StockCode"] != "") &
                (df["Quantity"] > 0) &
                (df["TotalPrice"] > 0)
            ]

            if df.empty:
                raise HTTPException(
                    status_code=400,
                    detail="No valid product sales found"
                )

            # 4. Aggregate product-level metrics
            grouped = (
                df.groupby("StockCode")
                .agg(
                    total_quantity=("Quantity", "sum"),
                    total_revenue=("TotalPrice", "sum"),
                    order_count=("InvoiceNo", "nunique"),
                    description=(
                        "Description",
                        get_best_description
                    )
                )
                .reset_index()
            )

            # 5. Prepare records for PostgreSQL
            records = []

            for row in grouped.itertuples(index=False):
                records.append(
                    ProductSummary(
                        dataset_id=dataset_id,
                        stock_code=str(row.StockCode),
                        description=row.description,
                        total_quantity=int(row.total_quantity),
                        total_revenue=Decimal(str(round(float(row.total_revenue), 2))),
                        order_count=int(row.order_count)
                    )
                )

            # 6. Persist product summaries
            db.add_all(records)
            db.commit()

        except HTTPException:
            db.rollback()
            raise

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=f"Product aggregation failed: {str(error)}"
            )

    # 7. Retrieve top products from PostgreSQL
    products = (
        db.query(ProductSummary)
        .filter(ProductSummary.dataset_id == dataset_id)
        .order_by(ProductSummary.total_revenue.desc())
        .limit(limit)
        .all()
    )

    return {
        "dataset_id": dataset_id,
        "products": [
            {
                "stock_code": item.stock_code,
                "description": item.description,
                "total_quantity": item.total_quantity,
                "total_revenue": float(item.total_revenue),
                "order_count": item.order_count
            }
            for item in products
        ]
    }
