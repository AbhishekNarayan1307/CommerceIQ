from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Dataset
from app.schemas.dataset import DatasetResponse

router = APIRouter(tags=["Datasets"])


@router.get(
    "/datasets",
    response_model=list[DatasetResponse]
)
def get_datasets(db: Session = Depends(get_db)):
    datasets = (
        db.query(Dataset)
        .order_by(Dataset.created_at.desc())
        .all()
    )

    return datasets