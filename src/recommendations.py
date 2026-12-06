"""Load and serve SKU-level pricing recommendations."""
from pathlib import Path
import pandas as pd

REQUIRED_OUTPUT_COLUMNS = {
    "sku_id", "current_price", "recommended_price",
    "predicted_quantity_at_recommended_price", "projected_volume_lift_pct",
    "estimated_current_profit", "estimated_optimized_profit", "elasticity",
}


def load_recommendations(path: str = "data/processed/optimized_prices.csv") -> pd.DataFrame:
    """Read recommendation output and validate its expected schema."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(
            f"Recommendation file not found: {file_path}. Run `python run_project.py` first."
        )
    frame = pd.read_csv(file_path)
    missing = REQUIRED_OUTPUT_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Recommendation output is missing columns: {sorted(missing)}")
    return frame


def get_recommendation(frame: pd.DataFrame, sku_id: str) -> dict | None:
    """Return one SKU recommendation as a JSON-compatible dictionary."""
    match = frame.loc[frame["sku_id"].astype(str) == str(sku_id)]
    if match.empty:
        return None
    record = match.iloc[0].where(pd.notna(match.iloc[0]), None).to_dict()
    # Convert NumPy scalar types to native Python types for JSON serialization.
    return {key: value.item() if hasattr(value, "item") else value
            for key, value in record.items()}
