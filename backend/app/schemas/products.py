from pydantic import BaseModel


class ProductSummaryResponse(BaseModel):
    stock_code: str
    description: str | None
    total_quantity: int
    total_revenue: float
    order_count: int


class TopProductsResponse(BaseModel):
    dataset_id: int
    products: list[ProductSummaryResponse]