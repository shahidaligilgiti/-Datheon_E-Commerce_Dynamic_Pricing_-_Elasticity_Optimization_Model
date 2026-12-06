"""Estimate SKU-level own-price elasticity with log-log OLS."""
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm


def estimate_elasticity(
    clean_data: pd.DataFrame,
    min_observations: int = 40,
    min_price_levels: int = 4,
) -> pd.DataFrame:
    """
    Fit ln(quantity) ~ ln(price) + weekday fixed effects for each SKU.
    Stockout observations and zero-quantity observations are excluded.
    """
    required = {
        "sku_id", "quantity_sold", "selling_price", "stockout", "date"
    }
    missing = required.difference(clean_data.columns)
    if missing:
        raise ValueError(f"Missing columns for elasticity model: {sorted(missing)}")

    data = clean_data.loc[
        (~clean_data["stockout"])
        & (clean_data["quantity_sold"] > 0)
        & (clean_data["selling_price"] > 0)
    ].copy()
    data["log_quantity"] = np.log(data["quantity_sold"])
    data["log_price"] = np.log(data["selling_price"])
    data["weekday"] = pd.to_datetime(data["date"]).dt.dayofweek

    results = []
    for sku, group in data.groupby("sku_id"):
        if len(group) < min_observations or group["selling_price"].nunique() < min_price_levels:
            results.append({
                "sku_id": sku, "observations": len(group),
                "elasticity": np.nan, "std_error": np.nan,
                "r_squared": np.nan, "status": "insufficient_data",
                "classification": "unavailable",
            })
            continue

        weekday_dummies = pd.get_dummies(
            group["weekday"].astype(int), prefix="weekday", drop_first=True, dtype=float
        )
        x = pd.concat(
            [group[["log_price"]].reset_index(drop=True),
             weekday_dummies.reset_index(drop=True)],
            axis=1,
        )
        x = sm.add_constant(x, has_constant="add")
        y = group["log_quantity"].reset_index(drop=True)

        try:
            model = sm.OLS(y, x).fit()
            beta = float(model.params["log_price"])
            if beta < -1.05:
                category = "elastic"
            elif beta > -0.95:
                category = "inelastic"
            else:
                category = "approximately_unit_elastic"

            results.append({
                "sku_id": sku,
                "observations": int(model.nobs),
                "elasticity": beta,
                "std_error": float(model.bse["log_price"]),
                "r_squared": float(model.rsquared),
                "status": "ok",
                "classification": category,
            })
        except (ValueError, np.linalg.LinAlgError, KeyError):
            results.append({
                "sku_id": sku, "observations": len(group),
                "elasticity": np.nan, "std_error": np.nan,
                "r_squared": np.nan, "status": "model_error",
                "classification": "unavailable",
            })

    return pd.DataFrame(results)


def save_elasticity_results(results: pd.DataFrame, output_path: str) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(path, index=False)
