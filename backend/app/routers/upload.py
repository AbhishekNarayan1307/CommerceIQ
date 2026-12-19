
import sys
import shutil
from pathlib import Path
from io import BytesIO
from decimal import Decimal

import pandas as pd

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Dataset
from app.schemas.upload import UploadResponse


# Make the project root importable
PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.src.preprocess import clean_transactions


PROCESSED_DIR = (
    PROJECT_ROOT / "ml" / "data" / "processed" / "datasets"
)

MAX_UPLOAD_SIZE = 100 * 1024 * 1024

router = APIRouter(tags=["Dataset Upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # 1. Validate file extension
    if not file.filename:
        raise HTTPException(400, "Filename is required")

    extension = Path(file.filename).suffix.lower()

    if extension not in {".csv", ".xlsx"}:
        raise HTTPException(
            400,
            "Only CSV and XLSX files are supported"
        )

    output_dir = None

    try:
        # 2. Read uploaded file
        contents = await file.read()

        if not contents:
            raise HTTPException(400, "Uploaded file is empty")

        if len(contents) > MAX_UPLOAD_SIZE:
            raise HTTPException(413, "File exceeds 100 MB limit")

        if extension == ".csv":
            raw_df = pd.read_csv(BytesIO(contents))
        else:
            raw_df = pd.read_excel(BytesIO(contents))

        raw_rows = len(raw_df)

        # 3. Clean using existing ML preprocessing module
        cleaned_sales, cancellations, _ = clean_transactions(raw_df)

        if cleaned_sales.empty:
            raise HTTPException(
                400,
                "No valid sales transactions found"
            )

        if "TotalPrice" not in cleaned_sales.columns:
            raise HTTPException(
                500,
                "Preprocessing output is missing TotalPrice"
            )

        clean_rows = len(cleaned_sales)

        gross_revenue = Decimal(
            str(cleaned_sales["TotalPrice"].sum())
        )

        # 4. Create dataset record and generate its ID
        dataset = Dataset(
            filename=Path(file.filename).name,
            file_path="pending",
            raw_rows=raw_rows,
            clean_rows=clean_rows,
            gross_revenue=gross_revenue,
            status="processed"
        )

        db.add(dataset)
        db.flush()

        # 5. Save cleaned data in dataset-specific Parquet files
        output_dir = PROCESSED_DIR / str(dataset.id)
        output_dir.mkdir(parents=True, exist_ok=True)

        sales_path = output_dir / "cleaned_sales.parquet"
        cancellations_path = output_dir / "cancellations.parquet"

        cleaned_sales.to_parquet(sales_path, index=False)
        cancellations.to_parquet(cancellations_path, index=False)

        # 6. Store the cleaned Parquet path in PostgreSQL
        dataset.file_path = str(sales_path.resolve())

        db.commit()
        db.refresh(dataset)

        # 7. Return API response
        return UploadResponse(
            dataset_id=dataset.id,
            filename=dataset.filename,
            raw_rows=dataset.raw_rows,
            clean_rows=dataset.clean_rows,
            gross_revenue=float(dataset.gross_revenue)
        )

    except HTTPException:
        db.rollback()

        if output_dir and output_dir.exists():
            shutil.rmtree(output_dir)

        raise

    except Exception as error:
        db.rollback()

        if output_dir and output_dir.exists():
            shutil.rmtree(output_dir)

        raise HTTPException(
            status_code=500,
            detail=f"Upload processing failed: {str(error)}"
        )

    finally:
        await file.close()
