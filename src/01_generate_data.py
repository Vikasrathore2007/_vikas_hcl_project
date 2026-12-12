"""Generate a reproducible synthetic retail dataset for market basket analysis.

Run from the project root with:
    python src/01_generate_data.py

The script writes two CSV files to data/raw. All records are fictional.
Some data-quality issues are deliberately injected for cleaning practice; see
DATASET_NOTES below for the exact design.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path


SEED = 20261212
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "data" / "raw"

# Dataset design
# ---------------
# products.csv: 20 rows, 4 columns
#   product_id (string), product_name (string), category (string),
#   unit_price (decimal)
#
# transactions.csv: 500 baskets, normally 2-6 lines per basket, 6 columns
#   transaction_id (string), transaction_date (ISO date), product_id (string),
#   product_name (string), quantity (integer), unit_price (decimal)
#
# Intentional quality issues in transactions.csv:
#   * 8 duplicate transaction-product rows
#   * 6 blank product_name cells
#   * 4 invalid quantities (zero or negative)
#   * 6 inconsistent product_name variants (case/spacing differences)
#   * 3 invalid dates
#   * 3 unknown product IDs
# These issues are seeded and stable. They are included so students can identify
# and document cleaning decisions before calculating product associations.

PRODUCTS = [
    ("P001", "Bread", "Bakery", 2.50),
    ("P002", "Milk", "Dairy", 1.80),
    ("P003", "Eggs", "Dairy", 3.20),
    ("P004", "Butter", "Dairy", 2.90),
    ("P005", "Cheese", "Dairy", 4.50),
    ("P006", "Apples", "Produce", 3.00),
    ("P007", "Bananas", "Produce", 2.20),
    ("P008", "Tomatoes", "Produce", 2.80),
    ("P009", "Pasta", "Pantry", 2.40),
    ("P010", "Pasta Sauce", "Pantry", 3.60),
    ("P011", "Rice", "Pantry", 4.00),
    ("P012", "Coffee", "Beverages", 6.50),
    ("P013", "Tea", "Beverages", 4.20),
    ("P014", "Orange Juice", "Beverages", 3.80),
    ("P015", "Cereal", "Breakfast", 4.70),
    ("P016", "Yogurt", "Dairy", 1.20),
    ("P017", "Chicken", "Meat", 8.50),
    ("P018", "Potatoes", "Produce", 3.40),
    ("P019", "Chips", "Snacks", 2.70),
    ("P020", "Chocolate", "Snacks", 2.10),
]


def write_csv(path: Path, columns: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def make_basket(rng: random.Random) -> list[str]:
    """Sample a basket with a few deliberate product associations."""
    basket: set[str] = set()
    pattern = rng.choice(["breakfast", "pasta", "snack", "produce", "mixed"])
    patterns = {
        "breakfast": ["P002", "P003", "P015", "P016", "P012", "P001"],
        "pasta": ["P009", "P010", "P005", "P008", "P001"],
        "snack": ["P019", "P020", "P007", "P014"],
        "produce": ["P006", "P007", "P008", "P018", "P002"],
        "mixed": ["P001", "P002", "P003", "P004", "P005", "P006", "P007",
                  "P008", "P009", "P011", "P012", "P013", "P014", "P015",
                  "P016", "P017", "P018", "P019", "P020"],
    }
    preferred = patterns[pattern]
    target_size = rng.randint(2, 6)
    while len(basket) < target_size:
        if rng.random() < 0.78:
            basket.add(rng.choice(preferred))
        else:
            basket.add(f"P{rng.randint(1, 20):03d}")
    return sorted(basket)


def main() -> None:
    rng = random.Random(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    product_rows = [
        {
            "product_id": product_id,
            "product_name": name,
            "category": category,
            "unit_price": f"{price:.2f}",
        }
        for product_id, name, category, price in PRODUCTS
    ]
    write_csv(
        OUTPUT_DIR / "products.csv",
        ["product_id", "product_name", "category", "unit_price"],
        product_rows,
    )

    product_lookup = {row[0]: (row[1], row[3]) for row in PRODUCTS}
    start_date = date(2025, 1, 1)
    rows: list[dict[str, object]] = []
    for basket_number in range(1, 501):
        transaction_id = f"T{basket_number:04d}"
        transaction_date = (start_date + timedelta(days=rng.randrange(180))).isoformat()
        for product_id in make_basket(rng):
            name, price = product_lookup[product_id]
            rows.append(
                {
                    "transaction_id": transaction_id,
                    "transaction_date": transaction_date,
                    "product_id": product_id,
                    "product_name": name,
                    "quantity": rng.randint(1, 3),
                    "unit_price": f"{price:.2f}",
                }
            )

    # Inject issues at stable, non-overlapping row positions (excluding header).
    # Duplicate rows: duplicate the first eight lines exactly.
    rows.extend(dict(row) for row in rows[:8])

    # Blank required product names.
    for index in (12, 47, 103, 211, 366, 701):
        if index < len(rows):
            rows[index]["product_name"] = ""

    # Invalid quantity values.
    for index, quantity in zip((31, 188, 455, 812), (0, -1, 0, -2)):
        if index < len(rows):
            rows[index]["quantity"] = quantity

    # Inconsistent spelling, case, or whitespace for otherwise known products.
    variants = {
        24: " bread ",
        92: "MILK",
        250: "Pasta  Sauce",
        518: " apples",
        744: "YOGURT ",
        950: "orange juice",
    }
    for index, value in variants.items():
        if index < len(rows):
            rows[index]["product_name"] = value

    # Invalid date strings.
    for index, value in ((61, "2025-02-30"), (399, "not-a-date"), (900, "")):
        if index < len(rows):
            rows[index]["transaction_date"] = value

    # Unknown product IDs that do not match the products table.
    for index, value in ((75, "P999"), (567, "P000"), (1001, "P888")):
        if index < len(rows):
            rows[index]["product_id"] = value

    write_csv(
        OUTPUT_DIR / "transactions.csv",
        [
            "transaction_id",
            "transaction_date",
            "product_id",
            "product_name",
            "quantity",
            "unit_price",
        ],
        rows,
    )

    print(f"Wrote {len(product_rows)} products to {OUTPUT_DIR / 'products.csv'}")
    print(f"Wrote {len(rows)} transaction lines to {OUTPUT_DIR / 'transactions.csv'}")
    print(f"Fixed random seed: {SEED}")


if __name__ == "__main__":
    main()
    