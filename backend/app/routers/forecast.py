
from pathlib import Path

import pandas as pd

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Dataset
from app.schemas.forecast import (
    ForecastRequest,
    ForecastResponse
)

router = APIRouter(tags=["Forecasting"])


@router.post(
    "/ml/forecast",
    response_model=ForecastResponse
)
def forecast_demand(
    payload: ForecastRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    # 1. Retrieve dataset metadata
    dataset = db.get(Dataset, payload.dataset_id)

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    file_path = Path(dataset.file_path)

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Processed dataset file not found"
        )

    # 2. Retrieve the loaded forecasting model
    bundle = request.app.state.models.get("forecasting")

    if bundle is None:
        raise HTTPException(
            status_code=503,
            detail="Forecasting model is not loaded"
        )

    model = bundle["model"]
    stock_code_encoding = bundle["stock_code_encoding"]
    features = bundle["features"]

    stock_code = payload.stock_code.strip()

    try:
        # 3. Load transaction history
        df = pd.read_parquet(
            file_path,
            columns=[
                "StockCode",
                "InvoiceDate",
                "Quantity"
            ]
        )

        df["StockCode"] = (
            df["StockCode"].astype("string").str.strip()
        )

        df["InvoiceDate"] = pd.to_datetime(
            df["InvoiceDate"],
            errors="coerce"
        )

        df["Quantity"] = pd.to_numeric(
            df["Quantity"],
            errors="coerce"
        )

        df = df.dropna(
            subset=["StockCode", "InvoiceDate", "Quantity"]
        )

        # Match the training pipeline: positive sales only
        df = df[df["Quantity"] > 0].copy()

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="No valid sales transactions found"
            )

        # 4. Identify the latest complete Monday-starting week
        latest_date = df["InvoiceDate"].max()

        latest_period = latest_date.to_period("W-SUN")

        latest_week_start = latest_period.start_time.normalize()
        latest_week_end = latest_period.end_time.normalize()

        if latest_date.normalize() < latest_week_end:
            latest_complete_week = (
                latest_week_start - pd.Timedelta(days=7)
            )
        else:
            latest_complete_week = latest_week_start

        # 5. Filter the requested product
        product_df = df[
            df["StockCode"] == stock_code
        ].copy()

        if product_df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"StockCode {stock_code} not found"
            )

        product_df["week_start"] = (
            product_df["InvoiceDate"]
            .dt.to_period("W-SUN")
            .dt.start_time
        )

        weekly_demand = (
            product_df.groupby("week_start")["Quantity"]
            .sum()
            .sort_index()
        )

        # Exclude incomplete weeks
        weekly_demand = weekly_demand[
            weekly_demand.index <= latest_complete_week
        ]

        # Match training eligibility: at least 8 active weeks
        active_weeks = int((weekly_demand > 0).sum())

        if active_weeks < 8:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Product has insufficient history. "
                    "At least 8 active weeks are required."
                )
            )

        # 6. Fill missing weeks with zero demand
        first_week = weekly_demand.index.min()

        all_weeks = pd.date_range(
            start=first_week,
            end=latest_complete_week,
            freq="W-MON"
        )

        weekly_demand = weekly_demand.reindex(
            all_weeks,
            fill_value=0
        )

        if len(weekly_demand) < 4:
            raise HTTPException(
                status_code=400,
                detail="Insufficient weekly history"
            )

        # 7. Calculate model features
        lag_1 = float(weekly_demand.iloc[-1])
        lag_2 = float(weekly_demand.iloc[-2])
        lag_4 = float(weekly_demand.iloc[-4])

        rolling_mean_4 = float(
            weekly_demand.tail(4).mean()
        )

        # Forecast the week immediately after the latest
        # complete historical week
        forecast_week = (
            latest_complete_week + pd.Timedelta(days=7)
        )

        month = int(forecast_week.month)

        week_of_year = int(
            forecast_week.isocalendar().week
        )

        stock_code_encoded = float(
            stock_code_encoding.get(stock_code, 0.0)
        )

        feature_values = {
            "lag_1": lag_1,
            "lag_2": lag_2,
            "lag_4": lag_4,
            "rolling_mean_4": rolling_mean_4,
            "month": month,
            "week_of_year": week_of_year,
            "stock_code_encoded": stock_code_encoded
        }

        # Preserve the exact feature order used in training
        X = pd.DataFrame(
            [[feature_values[name] for name in features]],
            columns=features
        )

        # 8. Generate prediction
        prediction = float(model.predict(X)[0])

        prediction = round(max(0.0, prediction), 2)

        # 9. Prepare the last 4 weeks of history
        history = [
            {
                "week": week.strftime("%Y-%m-%d"),
                "actual_qty": round(float(quantity), 2)
            }
            for week, quantity in weekly_demand.tail(4).items()
        ]

        return {
            "stock_code": stock_code,
            "horizon_weeks": 1,
            "history": history,
            "forecast": [
                {
                    "week": forecast_week.strftime("%Y-%m-%d"),
                    "predicted_qty": prediction
                }
            ],
            "note": "1-step direct forecast"
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Forecast calculation failed: {str(error)}"
        )
