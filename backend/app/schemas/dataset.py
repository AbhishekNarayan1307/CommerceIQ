from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DatasetResponse(BaseModel):
    id: int
    filename: str
    raw_rows: int
    clean_rows: int
    gross_revenue: float
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)