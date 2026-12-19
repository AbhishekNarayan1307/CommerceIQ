from pathlib import Path
import pandas as pd

NON_PRODUCT_CODES = {
    "POST", "DOT", "M", "BANK CHARGES", "ADJUST", "ADJUST2", "C2", "CRUK", "D"
}

def load_raw_data(path):
    path = Path(path)

    if path.suffix.lower() in [".xlsx", ".xls"]:
        return pd.read_excel(path)
    elif path.suffix.lower() == "csv":
        return pd.read_csv(path)

    else:
        raise ValueError("Unsupported file")


def clean_transactions(df):
    audit = {}
    df = df.copy()
    df["InvoiceNo"] = df["InvoiceNo"].astype(str)
    df["StockCode"] = df["StockCode"].astype(str)
    df["Description"] = df["Description"].astype("string")
    df["CustomerID"] = df["CustomerID"].astype("Int64")

    before = len(df)
    df = df.drop_duplicates()
    audit["duplicates_removed"] = before - len(df)


    required = ["InvoiceNo", "StockCode", "Quantity", "UnitPrice"]
    before = len(df)
    df = df.dropna(subset = required)
    audit["missing_required_fields"] = before - len(df)


    before = len(df)
    df = df[~df["StockCode"].astype(str).str.strip().isin(NON_PRODUCT_CODES)]
    audit["non_product_row_removed"] = before - len(df)


    is_cancelled = df["InvoiceNo"].astype(str).str.startswith("C")
    cancellations = df[is_cancelled].copy()


    positive_sales = df[
        ~is_cancelled & 
        (df["Quantity"] > 0) &
        (df["UnitPrice"] > 0)
    ].copy() 

    audit["cancellations"] = len(cancellations)
    audit["invalid_sales_removed"] = (
        len(df) - len(cancellations) - len(positive_sales)
    )

    positive_sales["TotalPrice"] = (
        positive_sales["Quantity"]*positive_sales["UnitPrice"]
    )
    return positive_sales, cancellations, audit


def save_processed_data(positive_sales, cancellations, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    positive_sales.to_parquet(
        output_dir / "cleaned_sales.parquet", index=False
    )

    cancellations.to_parquet(
        output_dir / "cancellations.parquet", index=False
    )

if __name__ == "__main__":
    raw_path = r"..\data\raw\Online Retail.xlsx"
    output_path = r"..\artifacts"

    df = load_raw_data(raw_path)
    sales, cancellations, audit = clean_transactions(df)

    save_processed_data(sales, cancellations, output_path)

    print("Sales rows:", len(sales))
    print("Cancellation rows:", len(cancellations))
    print("Audit:", audit)

