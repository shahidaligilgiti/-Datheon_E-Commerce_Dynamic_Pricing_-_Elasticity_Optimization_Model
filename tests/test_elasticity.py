import numpy as np
import pandas as pd
from src.elasticity import estimate_elasticity


def test_elasticity_returns_sku_result():
    rng = np.random.default_rng(7)
    prices = np.tile(np.linspace(10, 20, 10), 10)
    quantity = np.maximum(1, np.round(500 * prices ** -1.2)).astype(int)
    dates = pd.date_range("2025-01-01", periods=len(prices))
    frame = pd.DataFrame({
        "sku_id": "A",
        "date": dates,
        "selling_price": prices,
        "quantity_sold": quantity,
        "stockout": False,
    })
    result = estimate_elasticity(frame, min_observations=30, min_price_levels=4)
    assert len(result) == 1
    assert result.loc[0, "status"] == "ok"
    assert result.loc[0, "elasticity"] < 0
