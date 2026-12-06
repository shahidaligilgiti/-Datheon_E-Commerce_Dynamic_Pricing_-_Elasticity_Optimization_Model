"""Typed response schemas for the pricing recommendation API."""
from pydantic import BaseModel, Field


class PricingRecommendation(BaseModel):
    sku_id: str
    elasticity: float
    current_price: float = Field(ge=0)
    recommended_price: float = Field(gt=0)
    predicted_quantity_at_recommended_price: float = Field(ge=0)
    projected_volume_lift_pct: float
    estimated_current_profit: float
    estimated_optimized_profit: float
    estimated_profit_change_pct: float
    optimizer_success: bool


class RecommendationList(BaseModel):
    count: int
    recommendations: list[PricingRecommendation]


class HealthResponse(BaseModel):
    status: str
    recommendations_loaded: int
