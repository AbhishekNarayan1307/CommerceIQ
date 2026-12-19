
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    dataset_id: int = Field(gt=0)
    question: str = Field(min_length=3, max_length=1000)


class ChatResponse(BaseModel):
    answer: str
    route_used: str
    sources: list[str]
