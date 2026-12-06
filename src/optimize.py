"""Constrained per-SKU profit optimization using SciPy."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar


def optimize_sku_prices(
    clean_data: pd.DataFrame,
    elasticity_results: pd.DataFrame,
    min_markup: float = 0.05,
    max_price_multiple: float = 1.50,
) -> pd.DataFrame:
    """
    Maximize (price - unit_cost) * predicted_quantity for each SKU.

    Demand is predicted from the fitted log-log model using the latest
    non-stockout positive-sales observation as the reference point.
    """
    if not 0 <= min_markup < 2:
        raise ValueError("min_markup must be between 0 and 2.")
    if max_price_multiple <= 1:
        raise ValueError("max_price_multiple must be greater than 1.")

    usable = clean_data.loc[
        (~clean_data["stockout"])
        & (clean_data["quantity_sold"] > 0)
        & (clean_data["selling_price"] > 0)
    ].copy()
    usable = usable.sort_values("date")

    merged = elasticity_results.loc[
        elasticity_results["status"] == "ok"
    ].merge(
        usable.groupby("sku_id").tail(1)[
            ["sku_id", "selling_price", "unit_cost", "quantity_sold"]
        ],
        on="sku_id",
        how="inner",
    )

    rows = []
    for row in merged.itertuples(index=False):
        elasticity = float(row.elasticity)
        current_price = float(row.selling_price)
        unit_cost = float(row.unit_cost)
        current_quantity = float(row.quantity_sold)

        # A downward-sloping demand curve is required for this price model.
        if not np.isfinite(elasticity) or elasticity >= 0:
            continue

        lower = unit_cost * (1 + min_markup)
        upper = max(current_price * max_price_multiple, lower * 1.001)
        if lower >= upper:
            continue

        def predicted_quantity(price: float) -> float:
            return current_quantity * (price / current_price) ** elasticity

        def negative_profit(price: float) -> float:
            return -((price - unit_cost) * predicted_quantity(price))

        result = minimize_scalar(
            negative_profit, bounds=(lower, upper), method="bounded"
        )
        if not result.success:
            continue

        recommended_price = float(result.x)
        recommended_quantity = float(predicted_quantity(recommended_price))
        current_profit = (current_price - unit_cost) * current_quantity
        optimized_profit = (recommended_price - unit_cost) * recommended_quantity

        rows.append({
            "sku_id": row.sku_id,
            "elasticity": elasticity,
            "unit_cost": unit_cost,
            "current_price": current_price,
            "recommended_price": recommended_price,
            "current_quantity_reference": current_quantity,
            "predicted_quantity_at_recommended_price": recommended_quantity,
            "estimated_current_profit": current_profit,
            "estimated_optimized_profit": optimized_profit,
            "projected_volume_lift_pct": (
                (recommended_quantity / current_quantity - 1) * 100
                if current_quantity > 0 else np.nan
            ),
            "estimated_profit_change_pct": (
                (optimized_profit / current_profit - 1) * 100
                if current_profit > 0 else np.nan
            ),
            "optimizer_success": bool(result.success),
        })

    return pd.DataFrame(rows)


def save_optimization_results(results: pd.DataFrame, output_path: str) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(path, index=False)
