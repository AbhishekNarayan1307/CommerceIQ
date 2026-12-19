
from pydantic import BaseModel


class SegmentSummary(BaseModel):
    label: str
    count: int
    avg_recency: float
    avg_frequency: float
    avg_monetary: float


class CustomerSegmentsResponse(BaseModel):
    segments: list[SegmentSummary]
