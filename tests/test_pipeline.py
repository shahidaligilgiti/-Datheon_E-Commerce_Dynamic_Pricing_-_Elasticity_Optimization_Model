import pandas as pd
from src.data_pipeline import clean_sales_data


def test_cleaning_flags_stockout_and_price_anomaly():
    frame = pd.DataFrame({
        "date": ["2025-01-01", "2025-01-02", "2025-01-03"],
        "sku_id": ["A", "A", "A"],
        "quantity_sold": [5, 4, 3],
        "selling_price": [10.0, 10.0, 20.0],
        "unit_cost": [6.0, 6.0, 6.0],
        "stock_available": [10, 4, 10],
        "competitor_price": [11.0, 11.0, 19.0],
    })
    result = clean_sales_data(frame)
    assert len(result) == 3
    assert bool(result.loc[1, "stockout"])
    assert bool(result.loc[2, "price_anomaly"])
