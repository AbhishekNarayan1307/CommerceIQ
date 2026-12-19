
from pydantic import BaseModel, Field


class ForecastRequest(BaseModel):
    dataset_id: int = Field(gt=0)
    stock_code: str = Field(min_length=1, max_length=32)
    weeks_ahead: int = Field(default=1, ge=1, le=1)


class WeeklyHistory(BaseModel):
    week: str
    actual_qty: float


class WeeklyPrediction(BaseModel):
    week: str
    predicted_qty: float


class ForecastResponse(BaseModel):
    stock_code: str
    horizon_weeks: int
    history: list[WeeklyHistory]
    forecast: list[WeeklyPrediction]
    note: str
