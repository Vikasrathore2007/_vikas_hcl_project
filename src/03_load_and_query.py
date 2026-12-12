"""Build the SQLite star-schema database and export the project's SQL results.

Run from the project root:
    python src/03_load_and_query.py

Expected cleaned inputs (created by src/02_clean_data.py):
    data/clean/products_clean.csv
    data/clean/transactions_clean.csv
    data/clean/transactions_exceptions.csv  (not loaded; retained for review)

Outputs:
    data/market_basket.sqlite
    data/results/<query_name>.csv for each statement in sql/queries.sql

Only Python's standard library is required.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "clean"
DB_PATH = ROOT / "data" / "market_basket.sqlite"
RESULTS_DIR = ROOT / "data" / "results"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"
QUERIES_PATH = ROOT / "sql" / "queries.sql"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def date_key(value: str) -> int:
    parsed = date.fromisoformat(value)
    return parsed.year * 10000 + parsed.month * 100 + parsed.day


def load_data(connection: sqlite3.Connection) -> None:
    products = read_csv(CLEAN_DIR / "products_clean.csv")
    transactions = read_csv(CLEAN_DIR / "transactions_clean.csv")

    connection.executemany(
        """INSERT INTO dim_product (product_id, product_name, category, catalog_unit_price)
           VALUES (?, ?, ?, ?)""",
        [
            (row["product_id"], row["product_name"], row["category"], float(row["unit_price"]))
            for row in products
        ],
    )
    product_keys = {
        product_id: product_key
        for product_key, product_id in connection.execute(
            "SELECT product_key, product_id FROM dim_product"
        )
    }

    unique_transactions = sorted({row["transaction_id"] for row in transactions})
    connection.executemany(
        "INSERT INTO dim_transaction (transaction_id) VALUES (?)",
        [(transaction_id,) for transaction_id in unique_transactions],
    )
    transaction_keys = {
        transaction_id: transaction_key
        for transaction_key, transaction_id in connection.execute(
            "SELECT transaction_key, transaction_id FROM dim_transaction"
        )
    }

    unique_dates = sorted({row["transaction_date"] for row in transactions})
    date_rows = []
    for value in unique_dates:
        parsed = date.fromisoformat(value)
        date_rows.append(
            (
                date_key(value), value, parsed.year,
                (parsed.month - 1) // 3 + 1, parsed.month, parsed.day,
            )
        )
    connection.executemany(
        """INSERT INTO dim_date
           (date_key, full_date, calendar_year, quarter_number, month_number, day_of_month)
           VALUES (?, ?, ?, ?, ?, ?)""",
        date_rows,
    )

    fact_rows = []
    for row in transactions:
        fact_rows.append(
            (
                transaction_keys[row["transaction_id"]],
                product_keys[row["product_id"]],
                date_key(row["transaction_date"]),
                int(row["quantity"]),
                float(row["unit_price"]),
            )
        )
    connection.executemany(
        """INSERT INTO fact_sales
           (transaction_key, product_key, date_key, quantity, unit_price)
           VALUES (?, ?, ?, ?, ?)""",
        fact_rows,
    )


def split_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split statements using explicit -- QUERY: name markers."""
    queries: list[tuple[str, str]] = []
    current_name: str | None = None
    current_lines: list[str] = []
    marker = re.compile(r"^\s*--\s*QUERY:\s*([A-Za-z0-9_-]+)\s*$", re.IGNORECASE)
    for line in sql_text.splitlines():
        match = marker.match(line)
        if match:
            if current_name is not None:
                statement = "\n".join(current_lines).strip()
                if statement:
                    queries.append((current_name, statement))
            current_name = match.group(1)
            current_lines = []
        elif current_name is not None:
            current_lines.append(line)
    if current_name is not None:
        statement = "\n".join(current_lines).strip()
        if statement:
            queries.append((current_name, statement))
    if not queries:
        raise ValueError("No queries found. Add statements under -- QUERY: name markers in sql/queries.sql.")
    return queries


def export_results(connection: sqlite3.Connection) -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    queries = split_queries(QUERIES_PATH.read_text(encoding="utf-8"))
    for name, statement in queries:
        cursor = connection.execute(statement)
        with (RESULTS_DIR / f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([description[0] for description in cursor.description or []])
            writer.writerows(cursor.fetchall())
        print(f"Exported {name}.csv")
    return len(queries)


def main() -> None:
    required = [CLEAN_DIR / "products_clean.csv", CLEAN_DIR / "transactions_clean.csv"]
    missing = [path for path in required if not path.exists()]
    if missing:
        names = ", ".join(str(path.relative_to(ROOT)) for path in missing)
        raise FileNotFoundError(
            f"Missing cleaned input(s): {names}. Run python src/02_clean_data.py first."
        )
    if not SCHEMA_PATH.exists() or not QUERIES_PATH.exists():
        raise FileNotFoundError("Expected sql/schema.sql and sql/queries.sql in the project.")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Rebuild deterministically so reruns do not append duplicate rows.
    if DB_PATH.exists():
        DB_PATH.unlink()
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        load_data(connection)
        connection.commit()
        count = export_results(connection)
        print(f"Database: {DB_PATH}")
        print(f"Ran and exported {count} queries to {RESULTS_DIR}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
