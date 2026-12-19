from pydantic import BaseModel


class MonthlyRevenue(BaseModel):
    month: str
    revenue: float


class AnalyticsOverviewResponse(BaseModel):
    gross_revenue: float
    total_orders: int
    unique_customers: int
    aov: float
    monthly_series: list[MonthlyRevenue]