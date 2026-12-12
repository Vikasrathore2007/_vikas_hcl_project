"""Compute market basket KPIs and save four labeled PNG charts.

Run from the project root after cleaning the data:
    python src/04_analysis_charts.py

Outputs:
    reports/kpis.json
    reports/charts/monthly_trend.png
    reports/charts/by_region.png
    reports/charts/by_category.png
    reports/charts/problem_area.png

Assumption: revenue is quantity multiplied by the transaction-line unit_price;
all monetary values use the price units provided in the synthetic CSV.
Assumption: one unique transaction_id represents one basket.
The generated dataset has no region column. The region chart explicitly reports
that limitation rather than inventing or inferring region values.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "clean"
REPORT_DIR = ROOT / "reports"
CHART_DIR = REPORT_DIR / "charts"


def main() -> None:
    transaction_path = CLEAN_DIR / "transactions_clean.csv"
    product_path = CLEAN_DIR / "products_clean.csv"
    missing = [str(p) for p in (transaction_path, product_path) if not p.exists()]
    if missing:
        raise FileNotFoundError(
            "Missing cleaned data: " + ", ".join(missing)
            + ". Run python src/02_clean_data.py first."
        )

    transactions = pd.read_csv(
        transaction_path,
        parse_dates=["transaction_date"],
        dtype={"transaction_id": "string", "product_id": "string"},
    )
    products = pd.read_csv(
        product_path,
        dtype={"product_id": "string", "category": "string", "product_name": "string"},
    )
    data = transactions.merge(
        products[["product_id", "category", "product_name"]],
        on="product_id",
        how="left",
        validate="many_to_one",
    )
    data["revenue"] = data["quantity"] * data["unit_price"]
    data["month"] = data["transaction_date"].dt.to_period("M").astype(str)

    total_baskets = int(data["transaction_id"].nunique())
    total_lines = int(len(data))
    total_units = int(data["quantity"].sum())
    total_revenue = float(data["revenue"].sum())
    basket_value = data.groupby("transaction_id")["revenue"].sum()
    basket_size = data.groupby("transaction_id")["quantity"].sum()
    product_baskets = data.groupby("product_id")["transaction_id"].nunique()
    top_product_id = product_baskets.sort_values(ascending=False).index[0]
    top_product_name = products.set_index("product_id").loc[top_product_id, "product_name"]
    category_revenue = data.groupby("category")["revenue"].sum()
    top_category = str(category_revenue.idxmax())
    busiest_month = str(data.groupby("month")["revenue"].sum().idxmax())

    quality_log_path = CLEAN_DIR / "data_quality_log.csv"
    quality_log = pd.read_csv(quality_log_path) if quality_log_path.exists() else pd.DataFrame()
    issue_counts = {}
    if not quality_log.empty:
        issue_counts = {
            str(row.issue): int(row.rows_affected)
            for row in quality_log.itertuples(index=False)
        }

    kpis = {
        "dataset": "Synthetic retail market basket dataset",
        "assumptions": [
            "One unique transaction_id is one basket.",
            "Revenue is quantity multiplied by transaction-line unit_price.",
            "The source data has no region field; regional analysis is unavailable.",
        ],
        "transaction_line_count": total_lines,
        "basket_count": total_baskets,
        "distinct_product_count": int(data["product_id"].nunique()),
        "units_sold": total_units,
        "revenue": round(total_revenue, 2),
        "average_basket_value": round(float(basket_value.mean()), 2),
        "average_units_per_basket": round(float(basket_size.mean()), 2),
        "top_product_by_basket_reach": {
            "product_id": str(top_product_id),
            "product_name": str(top_product_name),
            "baskets": int(product_baskets.loc[top_product_id]),
        },
        "top_category_by_revenue": {
            "category": top_category,
            "revenue": round(float(category_revenue.loc[top_category]), 2),
        },
        "highest_revenue_month": busiest_month,
        "data_quality_rows_affected_by_issue": issue_counts,
        "region_analysis": None,
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "kpis.json").write_text(
        json.dumps(kpis, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Chart 1: monthly sales/revenue trend.
    monthly = data.groupby("month")["revenue"].sum().sort_index()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(monthly.index, monthly.values, marker="o", linewidth=2, color="#2563EB")
    ax.set_title("Monthly Sales Revenue")
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "monthly_trend.png", dpi=160)
    plt.close(fig)

    # Chart 2: the source schema has no region field; disclose that limitation.
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.axis("off")
    ax.set_title("Sales by Region", pad=18)
    ax.text(
        0.5, 0.5,
        "Region analysis unavailable\n\nThe dataset contains no region field.\nAdd a region column to analyze regional sales.",
        ha="center", va="center", fontsize=13, wrap=True,
        bbox={"boxstyle": "round,pad=0.8", "facecolor": "#EFF6FF", "edgecolor": "#93C5FD"},
    )
    fig.tight_layout()
    fig.savefig(CHART_DIR / "by_region.png", dpi=160)
    plt.close(fig)

    # Chart 3: sales revenue by catalog category.
    by_category = data.groupby("category")["revenue"].sum().sort_values()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(by_category.index.astype(str), by_category.values, color="#0F766E")
    ax.set_title("Sales Revenue by Product Category")
    ax.set_xlabel("Revenue")
    ax.set_ylabel("Product category")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "by_category.png", dpi=160)
    plt.close(fig)

    # Chart 4: data-quality problem area using cleaning log counts.
    if issue_counts:
        problem = pd.Series(issue_counts, dtype="int64").sort_values()
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.barh(problem.index, problem.values, color="#D97706")
        ax.set_title("Data Quality Problem Areas: Rows Affected")
        ax.set_xlabel("Rows affected (a row may appear under multiple issues)")
        ax.set_ylabel("Issue")
        ax.grid(axis="x", alpha=0.25)
    else:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.axis("off")
        ax.set_title("Data Quality Problem Areas")
        ax.text(0.5, 0.5, "No data_quality_log.csv was found.", ha="center", va="center", fontsize=13)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "problem_area.png", dpi=160)
    plt.close(fig)

    print(f"Saved KPIs to {REPORT_DIR / 'kpis.json'}")
    print(f"Saved 4 charts to {CHART_DIR}")


if __name__ == "__main__":
    main()
