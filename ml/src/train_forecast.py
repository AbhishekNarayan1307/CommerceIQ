from pathlib import Path
import json
import joblib

import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


# Paths
ML_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = ML_DIR / "data" / "processed" / "cleaned_sales.parquet"
ARTIFACT_DIR = ML_DIR / "artifacts"

MODEL_PATH = ARTIFACT_DIR / "demand_forecast.joblib"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"


# Configuration
RANDOM_STATE = 42
N_ESTIMATORS = 200
MAX_DEPTH = 10

MIN_HISTORY_WEEKS = 8
TRAIN_RATIO = 0.80

TARGET = "Quantity"

FEATURES = [
    "lag_1",
    "lag_2",
    "lag_4",
    "rolling_mean_4",
    "month",
    "week_of_year",
    "stock_code_encoded"
]



def load_data(path: Path) -> pd.DataFrame:

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    df = pd.read_parquet(path)

    required_columns = [
        "StockCode",
        "InvoiceDate",
        "Quantity"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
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
    ).copy()

    # Only positive sales demand
    df = df[
        (df["Quantity"] > 0) &
        (df["StockCode"].astype(str).str.strip() != "")
    ].copy()

    df["StockCode"] = df["StockCode"].astype(str).str.strip()

    if df.empty:
        raise ValueError("No valid product sales found.")

    return df




def prepare_weekly_demand(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()

    # Monday-starting weekly periods
    df["week_start"] = (
        df["InvoiceDate"]
        .dt.to_period("W-SUN")
        .dt.start_time
    )

    # Identify whether the last calendar week is incomplete
    latest_date = df["InvoiceDate"].max()

    latest_week_end = (
        latest_date.to_period("W-SUN").end_time.normalize()
    )

    latest_complete_week = (
        latest_date.to_period("W-SUN").start_time
    )

    if latest_date.normalize() < latest_week_end:
        latest_complete_week -= pd.Timedelta(days=7)

    # Aggregate weekly demand for each product
    weekly = (
        df.groupby(["StockCode", "week_start"])["Quantity"]
        .sum()
        .reset_index()
    )

    # Keep products with sufficient history
    weekly_counts = weekly.groupby("StockCode")["week_start"].nunique()

    eligible_products = weekly_counts[
        weekly_counts >= MIN_HISTORY_WEEKS
    ].index

    weekly = weekly[
        weekly["StockCode"].isin(eligible_products)
    ]

    # Remove the incomplete final week
    weekly = weekly[
        weekly["week_start"] <= latest_complete_week
    ]

    # Fill missing weeks with zero demand for each eligible product
    complete_series = []

    for stock_code, group in weekly.groupby("StockCode"):

        start_week = group["week_start"].min()

        all_weeks = pd.date_range(
            start=start_week,
            end=latest_complete_week,
            freq="W-MON"
        )

        product_demand = (
            group.set_index("week_start")["Quantity"]
            .reindex(all_weeks, fill_value=0)
        )

        product_df = pd.DataFrame({
            "StockCode": stock_code,
            "week_start": all_weeks,
            "Quantity": product_demand.values
        })

        complete_series.append(product_df)

    if not complete_series:
        raise ValueError(
            "No products have sufficient complete weekly history."
        )

    weekly_df = pd.concat(
        complete_series,
        ignore_index=True
    )

    return weekly_df




def create_features(weekly_df: pd.DataFrame) -> pd.DataFrame:

    weekly_df = weekly_df.copy()

    weekly_df = weekly_df.sort_values(
        ["StockCode", "week_start"]
    ).reset_index(drop=True)

    # Group by product
    grouped = weekly_df.groupby("StockCode")

    # Previous week's demand
    weekly_df["lag_1"] = grouped["Quantity"].shift(1)

    # Demand two weeks ago
    weekly_df["lag_2"] = grouped["Quantity"].shift(2)

    # Demand four weeks ago
    weekly_df["lag_4"] = grouped["Quantity"].shift(4)

    # Average demand of previous four weeks
    weekly_df["rolling_mean_4"] = (
        weekly_df.groupby("StockCode")["Quantity"]
        .transform(
            lambda x: x.shift(1).rolling(window=4).mean()
        )
    )

    # Seasonal features
    weekly_df["month"] = weekly_df["week_start"].dt.month

    weekly_df["week_of_year"] = (
        weekly_df["week_start"].dt.isocalendar().week.astype(int)
    )

    # Remove rows without sufficient historical information
    weekly_df = weekly_df.dropna(
        subset=["lag_1", "lag_2", "lag_4", "rolling_mean_4"]
    ).copy()

    return weekly_df






def split_data(df: pd.DataFrame):

    df = df.copy()

    # Find unique weeks in chronological order
    unique_weeks = sorted(df["week_start"].unique())

    # 80% of weeks for training
    split_index = int(len(unique_weeks) * TRAIN_RATIO)

    cutoff_date = unique_weeks[split_index]

    train_df = df[
        df["week_start"] < cutoff_date
    ].copy()

    test_df = df[
        df["week_start"] >= cutoff_date
    ].copy()

    # Frequency encoding learned only from training data
    stock_code_encoding = (
        train_df["StockCode"]
        .value_counts(normalize=True)
        .to_dict()
    )

    train_df["stock_code_encoded"] = (
        train_df["StockCode"].map(stock_code_encoding)
    )

    test_df["stock_code_encoded"] = (
        test_df["StockCode"]
        .map(stock_code_encoding)
        .fillna(0.0)
    )

    X_train = train_df[FEATURES]
    y_train = train_df[TARGET]

    X_test = test_df[FEATURES]
    y_test = test_df[TARGET]

    print("\nTrain-test split")
    print("----------------")
    print("Cutoff date:", cutoff_date)
    print("Training rows:", len(train_df))
    print("Testing rows:", len(test_df))
    print("Training weeks:", train_df["week_start"].nunique())
    print("Testing weeks:", test_df["week_start"].nunique())

    return (
        X_train,
        X_test,
        y_train,
        y_test,
        stock_code_encoding,
        cutoff_date
    )



def train_and_evaluate(
    X_train,
    X_test,
    y_train,
    y_test
):

    # --------------------------------
    # Model 1: Naive baseline
    # --------------------------------

    baseline_predictions = X_test["lag_1"].values

    baseline_mae = mean_absolute_error(
        y_test,
        baseline_predictions
    )

    baseline_rmse = np.sqrt(
        mean_squared_error(y_test, baseline_predictions)
    )

    # --------------------------------
    # Model 2: Random Forest
    # --------------------------------

    model = RandomForestRegressor(
        n_estimators=N_ESTIMATORS,
        max_depth=MAX_DEPTH,
        random_state=RANDOM_STATE,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    rf_predictions = model.predict(X_test)

    rf_mae = mean_absolute_error(
        y_test,
        rf_predictions
    )

    rf_rmse = np.sqrt(
        mean_squared_error(y_test, rf_predictions)
    )

    # --------------------------------
    # Print comparison
    # --------------------------------

    print("\nForecasting Model Comparison")
    print("----------------------------")

    print("\nNaive Baseline:")
    print("MAE:", round(baseline_mae, 4))
    print("RMSE:", round(baseline_rmse, 4))

    print("\nRandom Forest:")
    print("MAE:", round(rf_mae, 4))
    print("RMSE:", round(rf_rmse, 4))

    print("\nImprovement in MAE (%):")
    if baseline_mae > 0:
        improvement = (
            (baseline_mae - rf_mae) / baseline_mae
        ) * 100

        print(round(improvement, 2), "%")

    return model, {
        "baseline_mae": float(baseline_mae),
        "baseline_rmse": float(baseline_rmse),
        "rf_mae": float(rf_mae),
        "rf_rmse": float(rf_rmse)
    }




def save_artifacts(
    model,
    stock_code_encoding,
    cutoff_date,
    evaluation_metrics
):

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    # Save trained model and inference metadata
    model_bundle = {
        "model": model,
        "stock_code_encoding": stock_code_encoding,
        "features": FEATURES,
        "cutoff_date": str(pd.Timestamp(cutoff_date).date()),
        "model_config": {
            "n_estimators": N_ESTIMATORS,
            "max_depth": MAX_DEPTH,
            "random_state": RANDOM_STATE
        }
    }

    joblib.dump(model_bundle, MODEL_PATH)

    # Preserve metrics from Module A
    if METRICS_PATH.exists():
        with open(METRICS_PATH, "r") as file:
            metrics = json.load(file)
    else:
        metrics = {}

    metrics["forecast_1week"] = {
        "cutoff_date": str(pd.Timestamp(cutoff_date).date()),
        **evaluation_metrics
    }

    with open(METRICS_PATH, "w") as file:
        json.dump(metrics, file, indent=4)

    print("\nForecast artifacts saved successfully!")
    print("Model:", MODEL_PATH)
    print("Metrics:", METRICS_PATH)




if __name__ == "__main__":

    df = load_data(DATA_PATH)

    weekly_df = prepare_weekly_demand(df)

    feature_df = create_features(weekly_df)

    (
        X_train,
        X_test,
        y_train,
        y_test,
        stock_code_encoding,
        cutoff_date
    ) = split_data(feature_df)

    model, evaluation_metrics = train_and_evaluate(
        X_train,
        X_test,
        y_train,
        y_test
    )
    save_artifacts(
        model,
        stock_code_encoding,
        cutoff_date,
        evaluation_metrics
    )