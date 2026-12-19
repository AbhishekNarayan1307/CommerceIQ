from pathlib import Path
import joblib
import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parent.parent
ARTIFACT_DIR = ML_DIR / "artifacts"

RFM_MODEL_PATH = ARTIFACT_DIR / "rfm_kmeans.joblib"
FORECAST_MODEL_PATH = ARTIFACT_DIR / "demand_forecast.joblib"






def predict_customer_segment(recency, frequency, monetary):

    bundle = joblib.load(RFM_MODEL_PATH)

    scaler = bundle["scaler"]
    model = bundle["model"]
    label_map = bundle["cluster_label_map"]

    features = pd.DataFrame([{
        "Recency": recency,
        "Frequency": frequency,
        "Monetary": monetary
    }])

    features_log = np.log1p(features)
    features_scaled = scaler.transform(features_log)

    cluster = int(model.predict(features_scaled)[0])

    return {
        "cluster": cluster,
        "segment": label_map[cluster]
    }







def predict_product_demand(
    stock_code,
    lag_1,
    lag_2,
    lag_4,
    rolling_mean_4,
    month,
    week_of_year
):

    bundle = joblib.load(FORECAST_MODEL_PATH)

    model = bundle["model"]
    encoding = bundle["stock_code_encoding"]
    features = bundle["features"]

    stock_code = str(stock_code)

    input_data = pd.DataFrame([{
        "lag_1": lag_1,
        "lag_2": lag_2,
        "lag_4": lag_4,
        "rolling_mean_4": rolling_mean_4,
        "month": month,
        "week_of_year": week_of_year,
        "stock_code_encoded": encoding.get(stock_code, 0.0)
    }])

    prediction = model.predict(input_data[features])[0]

    return max(0, round(float(prediction), 2))






if __name__ == "__main__":

    customer_result = predict_customer_segment(
        recency=10,
        frequency=15,
        monetary=8000
    )

    print("\nCustomer Prediction:")
    print(customer_result)

    demand_result = predict_product_demand(
        stock_code="10002",
        lag_1=70,
        lag_2=138,
        lag_4=2,
        rolling_mean_4=62.75,
        month=12,
        week_of_year=50
    )

    print("\nDemand Prediction:")
    print("Predicted quantity:", demand_result)

