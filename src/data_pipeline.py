"""Validation and cleaning for daily SKU sales records."""
from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {
    "date", "sku_id", "quantity_sold", "selling_price",
    "unit_cost", "stock_available", "competitor_price",
}


def clean_sales_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Clean records while preserving stockout and price-anomaly indicators."""
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    data = frame.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    numeric_cols = [
        "quantity_sold", "selling_price", "unit_cost",
        "stock_available", "competitor_price",
    ]
    for col in numeric_cols:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data = data.drop_duplicates().copy()
    data = data.dropna(subset=[
        "date", "sku_id", "quantity_sold", "selling_price", "unit_cost"
    ]).copy()

    valid = (
        (data["quantity_sold"] >= 0)
        & (data["unit_cost"] > 0)
        & (data["selling_price"] > 0)
        & (data["stock_available"].fillna(0) >= 0)
        & (data["competitor_price"].isna() | (data["competitor_price"] > 0))
    )
    data = data.loc[valid].copy()

    data["stockout"] = data["quantity_sold"] >= data["stock_available"]
    data["weekday"] = data["date"].dt.day_name()

    # Flag extreme day-over-day price moves; do not silently delete them.
    data = data.sort_values(["sku_id", "date"]).reset_index(drop=True)
    previous_price = data.groupby("sku_id")["selling_price"].shift(1)
    pct_change = data["selling_price"].div(previous_price).sub(1)
    data["price_change_pct"] = pct_change
    data["price_anomaly"] = pct_change.abs() > 0.50

    return data.reset_index(drop=True)


def load_and_clean(input_path: str, output_path: str) -> pd.DataFrame:
    raw = pd.read_csv(input_path)
    cleaned = clean_sales_data(raw)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(destination, index=False)
    return cleaned
