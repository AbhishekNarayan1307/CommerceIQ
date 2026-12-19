
from pydantic import BaseModel


class UploadResponse(BaseModel):
    dataset_id: int
    filename: str
    raw_rows: int
    clean_rows: int
    gross_revenue: float
