
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Dataset, CustomerSegment
from app.schemas.segments import CustomerSegmentsResponse

router = APIRouter(tags=["Customers"])


@router.get(
    "/customers/segments",
    response_model=CustomerSegmentsResponse
)
def get_customer_segments(
    request: Request,
    dataset_id: int,
    db: Session = Depends(get_db)
):
    # 1. Find dataset
    dataset = db.get(Dataset, dataset_id)

    if dataset is None:
        raise HTTPException(404, "Dataset not found")

    file_path = Path(dataset.file_path)

    if not file_path.exists():
        raise HTTPException(404, "Dataset file not found")

    # 2. Check whether segmentation already exists
    existing_count = (
        db.query(CustomerSegment)
        .filter(CustomerSegment.dataset_id == dataset_id)
        .count()
    )

    if existing_count == 0:

        # 3. Load uploaded transaction data
        df = pd.read_parquet(
            file_path,
            columns=[
                "InvoiceNo",
                "InvoiceDate",
                "CustomerID",
                "TotalPrice"
            ]
        )

        df = df.dropna(
            subset=[
                "InvoiceNo",
                "InvoiceDate",
                "CustomerID",
                "TotalPrice"
            ]
        ).copy()

        df["InvoiceDate"] = pd.to_datetime(
            df["InvoiceDate"],
            errors="coerce"
        )

        df["TotalPrice"] = pd.to_numeric(
            df["TotalPrice"],
            errors="coerce"
        )

        df = df.dropna(
            subset=["InvoiceDate", "TotalPrice"]
        )

        df = df[df["CustomerID"].notna()]

        if df.empty:
            raise HTTPException(
                400,
                "No valid customer transactions found"
            )

        # 4. Calculate RFM
        snapshot_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

        rfm = (
            df.groupby("CustomerID")
            .agg(
                Recency=(
                    "InvoiceDate",
                    lambda x: (snapshot_date - x.max()).days
                ),
                Frequency=("InvoiceNo", "nunique"),
                Monetary=("TotalPrice", "sum")
            )
            .reset_index()
        )

        rfm = rfm[
            (rfm["Frequency"] > 0) &
            (rfm["Monetary"] > 0)
        ].copy()

        if rfm.empty:
            raise HTTPException(
                400,
                "Unable to calculate valid RFM values"
            )

        # 5. Load previously initialized K-Means bundle
        bundle = request.app.state.models.get("segmentation")

        if bundle is None:
            raise HTTPException(
                503,
                "Segmentation model is not loaded"
            )

        scaler = bundle["scaler"]
        model = bundle["model"]

        label_map = bundle.get(
            "cluster_label_map",
            bundle.get("label_map", {})
        )

        features = bundle.get(
            "features",
            ["Recency", "Frequency", "Monetary"]
        )

        # 6. Apply the SAME transformation used during training
        X = rfm[features]

        X_log = np.log1p(X)
        X_scaled = scaler.transform(X_log)

        clusters = model.predict(X_scaled)

        rfm["cluster"] = clusters

        rfm["segment_label"] = [
            label_map.get(
                int(cluster),
                label_map.get(str(int(cluster)), f"Cluster {cluster}")
            )
            for cluster in clusters
        ]

        # 7. Save individual customer segments in PostgreSQL
        records = [
            CustomerSegment(
                dataset_id=dataset_id,
                customer_id=str(row.CustomerID),
                recency=int(row.Recency),
                frequency=int(row.Frequency),
                monetary=Decimal(str(row.Monetary)),
                segment_label=row.segment_label
            )
            for row in rfm.itertuples(index=False)
        ]

        try:
            db.add_all(records)
            db.commit()

        except Exception:
            db.rollback()
            raise

    # 8. Retrieve stored segment records
    segments = (
        db.query(
            CustomerSegment.segment_label,
            CustomerSegment.id
        )
        .filter(CustomerSegment.dataset_id == dataset_id)
        .all()
    )

    customer_records = (
        db.query(CustomerSegment)
        .filter(CustomerSegment.dataset_id == dataset_id)
        .all()
    )

    if not customer_records:
        return {"segments": []}

    # 9. Aggregate segment statistics
    segment_df = pd.DataFrame([
        {
            "label": item.segment_label,
            "recency": item.recency,
            "frequency": item.frequency,
            "monetary": float(item.monetary)
        }
        for item in customer_records
    ])

    summary = (
        segment_df.groupby("label")
        .agg(
            count=("label", "size"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean")
        )
        .reset_index()
        .sort_values("avg_monetary", ascending=False)
    )

    return {
        "segments": [
            {
                "label": row.label,
                "count": int(row.count),
                "avg_recency": round(float(row.avg_recency), 2),
                "avg_frequency": round(float(row.avg_frequency), 2),
                "avg_monetary": round(float(row.avg_monetary), 2)
            }
            for row in summary.itertuples(index=False)
        ]
    }
