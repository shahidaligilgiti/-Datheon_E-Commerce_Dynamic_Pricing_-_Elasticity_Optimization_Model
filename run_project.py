"""Run all four milestones of the pricing optimization project."""
from pathlib import Path
import argparse
import matplotlib.pyplot as plt

from src.generate_data import generate_sales_data
from src.data_pipeline import clean_sales_data
from src.elasticity import estimate_elasticity
from src.optimize import optimize_sku_prices
from src.reporting import generate_executive_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skus", type=int, default=500)
    parser.add_argument("--days", type=int, default=180)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    raw_dir = Path("data/raw")
    processed_dir = Path("data/processed")
    figures_dir = Path("reports/figures")
    for directory in (raw_dir, processed_dir, figures_dir):
        directory.mkdir(parents=True, exist_ok=True)

    print("[1/4] Generating and cleaning synthetic sales data...")
    raw = generate_sales_data(args.skus, args.days, args.seed)
    raw.to_csv(raw_dir / "sales_history.csv", index=False)
    clean = clean_sales_data(raw)
    clean.to_csv(processed_dir / "clean_sales.csv", index=False)
    print(
        f"      {len(raw):,} generated; {len(clean):,} retained; "
        f"{int(clean['stockout'].sum()):,} stockouts flagged."
    )

    print("[2/4] Estimating SKU-level log-log price elasticity...")
    elasticity = estimate_elasticity(clean)
    elasticity.to_csv(processed_dir / "elasticity_results.csv", index=False)
    fitted = int((elasticity["status"] == "ok").sum())
    print(f"      Successfully fitted models for {fitted}/{args.skus} SKUs.")

    print("[3/4] Optimizing prices using SciPy...")
    optimized = optimize_sku_prices(clean, elasticity)
    optimized.to_csv(processed_dir / "optimized_prices.csv", index=False)
    print(f"      Produced {len(optimized)} price recommendations.")

    valid_elasticities = elasticity.loc[
        elasticity["status"] == "ok", "elasticity"
    ].dropna()
    if not valid_elasticities.empty:
        plt.figure(figsize=(9, 5))
        plt.hist(valid_elasticities, bins=30, edgecolor="black")
        plt.axvline(-1, linestyle="--", label="Unit elasticity (-1)")
        plt.title("Estimated Own-Price Elasticity Distribution")
        plt.xlabel("Estimated elasticity")
        plt.ylabel("Number of SKUs")
        plt.legend()
        plt.tight_layout()
        plt.savefig(figures_dir / "elasticity_distribution.png", dpi=160)
        plt.close()

    if not optimized.empty:
        plt.figure(figsize=(8, 5))
        totals = [
            optimized["estimated_current_profit"].sum(),
            optimized["estimated_optimized_profit"].sum(),
        ]
        plt.bar(["Reference-price profit", "Optimized-price profit"], totals)
        plt.title("Model-Estimated Profit Comparison")
        plt.ylabel("Estimated profit (currency units)")
        plt.tight_layout()
        plt.savefig(figures_dir / "profit_comparison.png", dpi=160)
        plt.close()

    print("[4/4] Generating pricing recommendation executive report...")
    generate_executive_report(clean, elasticity, optimized)
    print("      Wrote reports/executive_report.md")
    print("\nAll four milestones completed.")
    print("Start the API with: uvicorn api.main:app --reload")
    print("Interactive API tester: http://127.0.0.1:8000/docs")
    print("Reminder: all generated data and resulting business estimates are synthetic.")


if __name__ == "__main__":
    main()
