import pandas as pd
from src.recommendations import get_recommendation


def test_get_recommendation_returns_sku_record():
    frame = pd.DataFrame({
        "sku_id": ["SKU0001"],
        "current_price": [10.0],
        "recommended_price": [11.0],
        "predicted_quantity_at_recommended_price": [90.0],
        "projected_volume_lift_pct": [-10.0],
        "estimated_current_profit": [400.0],
        "estimated_optimized_profit": [450.0],
        "elasticity": [-1.2],
    })
    result = get_recommendation(frame, "SKU0001")
    assert result["recommended_price"] == 11.0
    assert result["projected_volume_lift_pct"] == -10.0
    assert get_recommendation(frame, "MISSING") is None
