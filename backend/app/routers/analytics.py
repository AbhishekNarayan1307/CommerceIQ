from pathlib import Path

import pandas as pd

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Dataset
from app.schemas.analytics import AnalyticsOverviewResponse

router = APIRouter(tags=["Analytics"])


@router.get(
    "/analytics/overview",
    response_model=AnalyticsOverviewResponse
)
def get_analytics_overview(
    dataset_id: int = Query(..., gt=0),
    db: Session = Depends(get_db)
):
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise HTTPException(404, "Dataset not found")

    file_path = Path(dataset.file_path)

    if not file_path.exists():
        raise HTTPException(404, "Processed dataset file not found")

    try:
        df = pd.read_parquet(
            file_path,
            columns=[
                "InvoiceNo",
                "InvoiceDate",
                "CustomerID",
                "TotalPrice"
            ]
        )

        df["InvoiceDate"] = pd.to_datetime(
            df["InvoiceDate"], errors="coerce"
        )

        df["TotalPrice"] = pd.to_numeric(
            df["TotalPrice"], errors="coerce"
        ).fillna(0)

        gross_revenue = float(dataset.gross_revenue or 0)

        total_orders = int(df["InvoiceNo"].nunique())

        unique_customers = int(df["CustomerID"].nunique())

        aov = (
            gross_revenue / total_orders
            if total_orders > 0 else 0.0
        )

        monthly_df = df.dropna(
            subset=["InvoiceDate"]
        ).copy()

        monthly_df["month"] = (
            monthly_df["InvoiceDate"].dt.strftime("%Y-%m")
        )

        monthly = (
            monthly_df.groupby("month", as_index=False)["TotalPrice"]
            .sum()
            .sort_values("month")
        )

        monthly_series = [
            {
                "month": row.month,
                "revenue": round(float(row.TotalPrice), 2)
            }
            for row in monthly.itertuples(index=False)
        ]

        return {
            "gross_revenue": round(gross_revenue, 2),
            "total_orders": total_orders,
            "unique_customers": unique_customers,
            "aov": round(aov, 2),
            "monthly_series": monthly_series
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Analytics calculation failed: {str(error)}"
        )