import pandas as pd
from src.optimize import optimize_sku_prices


def test_optimizer_respects_price_bounds():
    clean = pd.DataFrame({
        "sku_id": ["A", "A"],
        "date": pd.to_datetime(["2025-01-01", "2025-01-02"]),
        "stockout": [False, False],
        "quantity_sold": [100, 95],
        "selling_price": [10.0, 10.0],
        "unit_cost": [6.0, 6.0],
    })
    elasticity = pd.DataFrame({
        "sku_id": ["A"], "status": ["ok"], "elasticity": [-1.2]
    })
    result = optimize_sku_prices(clean, elasticity)
    assert len(result) == 1
    assert result.loc[0, "recommended_price"] >= 6.0 * 1.05
    assert result.loc[0, "recommended_price"] <= 10.0 * 1.50
