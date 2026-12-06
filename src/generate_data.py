"""Generate reproducible synthetic daily sales history for 500 SKUs."""
from pathlib import Path
import numpy as np
import pandas as pd


def generate_sales_data(
    n_skus: int = 500,
    n_days: int = 180,
    seed: int = 42,
    start_date: str = "2025-01-01",
) -> pd.DataFrame:
    """Create synthetic sales observations; these are not real business records."""
    if n_skus < 1 or n_days < 30:
        raise ValueError("n_skus must be positive and n_days must be at least 30.")

    rng = np.random.default_rng(seed)
    dates = pd.date_range(start=start_date, periods=n_days, freq="D")
    rows = []

    for sku_num in range(1, n_skus + 1):
        sku = f"SKU{sku_num:04d}"
        base_price = rng.uniform(8.0, 180.0)
        unit_cost = base_price * rng.uniform(0.42, 0.78)
        true_elasticity = rng.uniform(-2.1, -0.35)
        base_demand = rng.uniform(35, 220)
        competitor_price = base_price * rng.uniform(0.92, 1.08)

        for day_index, date in enumerate(dates):
            # Prices move occasionally, creating within-SKU variation.
            if day_index == 0 or rng.random() < 0.055:
                base_price *= rng.uniform(0.94, 1.065)

            weekday_factor = 1.0 + (0.16 if date.dayofweek in (5, 6) else 0.0)
            seasonal_factor = 1.0 + 0.10 * np.sin(2 * np.pi * day_index / 90)
            expected = (
                base_demand
                * (base_price / 30.0) ** true_elasticity
                * weekday_factor
                * seasonal_factor
            )
            demand = max(0, int(rng.poisson(max(expected, 1))))
            stock_available = int(max(0, demand + rng.integers(-8, 35)))

            # A small number of records are stockouts: observed sales are capped.
            if rng.random() < 0.035:
                stock_available = int(rng.integers(0, max(1, demand // 2 + 1)))
            quantity_sold = min(demand, stock_available)

            # Rare anomalous price records are deliberately included for cleaning.
            recorded_price = base_price
            if rng.random() < 0.002:
                recorded_price *= rng.choice([0.35, 2.8])

            rows.append(
                {
                    "date": date,
                    "sku_id": sku,
                    "quantity_sold": quantity_sold,
                    "selling_price": round(float(recorded_price), 2),
                    "unit_cost": round(float(unit_cost), 2),
                    "stock_available": stock_available,
                    "competitor_price": round(
                        float(competitor_price * rng.uniform(0.97, 1.03)), 2
                    ),
                }
            )

    return pd.DataFrame(rows)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skus", type=int, default=500)
    parser.add_argument("--days", type=int, default=180)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="data/raw/sales_history.csv")
    args = parser.parse_args()

    frame = generate_sales_data(args.skus, args.days, args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    print(f"Generated {len(frame):,} rows at {output}")


if __name__ == "__main__":
    main()
