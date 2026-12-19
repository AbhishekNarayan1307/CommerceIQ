from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


# Paths
ML_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = ML_DIR / "data" / "processed" / "cleaned_sales.parquet"
ARTIFACT_DIR = ML_DIR / "artifacts"

MODEL_PATH = ARTIFACT_DIR / "rfm_kmeans.joblib"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"


# Model configuration
N_CLUSTERS = 4
RANDOM_STATE = 42

RFM_FEATURES = ["Recency", "Frequency", "Monetary"]


def load_data(path: Path) -> pd.DataFrame:

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    df = pd.read_parquet(path)

    required_columns = [
        "InvoiceNo",
        "InvoiceDate",
        "CustomerID",
        "TotalPrice"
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

    df["TotalPrice"] = pd.to_numeric(
        df["TotalPrice"],
        errors="coerce"
    )

    # RFM requires identified customers
    df = df.dropna(
        subset=["CustomerID", "InvoiceDate", "TotalPrice"]
    ).copy()

    if df.empty:
        raise ValueError("No valid customer transactions found.")

    return df


def calculate_rfm(df: pd.DataFrame) -> pd.DataFrame:

    # Reference date: one day after the latest transaction
    snapshot_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)

    rfm = df.groupby("CustomerID").agg(
        Recency=(
            "InvoiceDate",
            lambda x: (snapshot_date - x.max()).days
        ),

        Frequency=(
            "InvoiceNo",
            "nunique"
        ),

        Monetary=(
            "TotalPrice",
            "sum"
        )
    ).reset_index()

    # Remove invalid RFM records
    rfm = rfm[
        (rfm["Frequency"] > 0) &
        (rfm["Monetary"] > 0)
    ].copy()

    if rfm.empty:
        raise ValueError("RFM calculation produced no valid customers.")

    return rfm







def train_model(rfm: pd.DataFrame):

    # Select RFM features
    X = rfm[RFM_FEATURES].copy()

    # Reduce right skewness
    X_log = np.log1p(X)

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_log)

    # Train K-Means
    kmeans = KMeans(
        n_clusters=N_CLUSTERS,
        random_state=RANDOM_STATE,
        n_init=10
    )

    cluster_labels = kmeans.fit_predict(X_scaled)

    # Attach cluster IDs to RFM dataframe
    rfm = rfm.copy()
    rfm["Cluster"] = cluster_labels

    # Calculate silhouette score
    score = silhouette_score(X_scaled, cluster_labels)

    print("\nK-Means Training Results")
    print("------------------------")
    print("Number of clusters:", N_CLUSTERS)
    print("Silhouette Score:", round(score, 4))
    print("\nCustomers per cluster:")
    print(rfm["Cluster"].value_counts().sort_index())

    return rfm, scaler, kmeans, score




def build_cluster_label_map(rfm: pd.DataFrame) -> dict:

    # Calculate average RFM values for each cluster
    summary = rfm.groupby("Cluster")[RFM_FEATURES].mean()

    # Rank each cluster based on customer behavior
    score = (
        summary["Monetary"].rank()
        + summary["Frequency"].rank()
        + summary["Recency"].rank(ascending=False)
    )

    # Highest score = best customer segment
    ordered_ids = score.sort_values(ascending=False).index.tolist()

    labels = [
    "Champions",
    "Loyal Customers",
    "Recent Low-Value",
    "Hibernating"   
    ]

    return {
        int(cluster_id): labels[index]
        for index, cluster_id in enumerate(ordered_ids)
    }







def save_artifacts(scaler, kmeans, cluster_label_map, rfm, score):

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    # Save trained model bundle
    model_bundle = {
        "scaler": scaler,
        "model": kmeans,
        "cluster_label_map": cluster_label_map,
        "features": RFM_FEATURES
    }

    joblib.dump(model_bundle, MODEL_PATH)

    # Load existing metrics to preserve other modules' results
    if METRICS_PATH.exists():
        with open(METRICS_PATH, "r") as file:
            metrics = json.load(file)
    else:
        metrics = {}

    # Update segmentation metrics
    metrics["segmentation"] = {
        "n_clusters": N_CLUSTERS,
        "silhouette_score": float(score),
        "n_customers": int(len(rfm))
    }

    with open(METRICS_PATH, "w") as file:
        json.dump(metrics, file, indent=4)

    print("\nArtifacts saved successfully!")
    print("Model:", MODEL_PATH)
    print("Metrics:", METRICS_PATH)




if __name__ == "__main__":

    df = load_data(DATA_PATH)

    rfm = calculate_rfm(df)

    rfm, scaler, kmeans, score = train_model(rfm)

    cluster_label_map = build_cluster_label_map(rfm)

    rfm["Segment"] = rfm["Cluster"].map(cluster_label_map)

    print("\nCluster Label Mapping:")
    print(cluster_label_map)

    print("\nSegment Distribution:")
    print(rfm["Segment"].value_counts())

    print("\nCluster Summary:")
    print(
        rfm.groupby("Segment")[RFM_FEATURES]
        .mean()
        .round(2)
    )

    save_artifacts(
        scaler,
        kmeans,
        cluster_label_map,
        rfm,
        score
    )