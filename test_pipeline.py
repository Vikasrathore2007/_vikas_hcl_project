"""Lightweight pipeline checks for cleaned CSVs and the SQLite star schema.

Run from the project root after cleaning and loading:
    python tests/test_pipeline.py

The script prints PASS/FAIL for each check, writes reports/test_results.csv,
and exits with status 1 if any check fails or required input is missing.
"""

from __future__ import annotations

import csv
import sqlite3
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
# Support both tests/test_pipeline.py and test_pipeline.py in the project root.
if (SCRIPT_DIR / "data").exists():
    ROOT = SCRIPT_DIR
elif (SCRIPT_DIR.parent / "data").exists():
    ROOT = SCRIPT_DIR.parent
else:
    ROOT = Path.cwd()
CLEAN_DIR = ROOT / "data" / "clean"
DB_PATH = ROOT / "data" / "market_basket.sqlite"
REPORT_PATH = ROOT / "reports" / "test_results.csv"
REQUIRED_PRODUCTS = {"product_id", "product_name", "category", "unit_price"}
REQUIRED_FACT = {
    "transaction_id", "transaction_date", "product_id", "product_name",
    "quantity", "unit_price",
}


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        return list(reader.fieldnames or []), list(reader)


def add_result(results: list[dict[str, str]], name: str, passed: bool, detail: str) -> None:
    status = "PASS" if passed else "FAIL"
    results.append({"test_case": name, "status": status, "details": detail})
    print(f"{status}: {name} — {detail}")


def run_tests() -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    products_path = CLEAN_DIR / "products_clean.csv"
    facts_path = CLEAN_DIR / "transactions_clean.csv"
    required_paths = (products_path, facts_path, DB_PATH)
    missing = [str(path.relative_to(ROOT)) for path in required_paths if not path.exists()]
    if missing:
        for name in (
            "no duplicate keys", "no missing required fields", "valid value ranges",
            "Python total equals SQL total", "every fact row has matching dimensions",
        ):
            add_result(results, name, False, "Missing required input(s): " + ", ".join(missing))
        return results

    product_headers, products = read_csv(products_path)
    fact_headers, facts = read_csv(facts_path)

    # Check key uniqueness in dimension inputs and at the transaction-product grain.
    product_ids = [row.get("product_id", "").strip() for row in products]
    transaction_ids = [row.get("transaction_id", "").strip() for row in facts]
    natural_fact_keys = [
        (row.get("transaction_id", "").strip(), row.get("product_id", "").strip())
        for row in facts
    ]
    duplicate_detail = []
    if len(product_ids) != len(set(product_ids)):
        duplicate_detail.append("duplicate products.product_id")
    if len(natural_fact_keys) != len(set(natural_fact_keys)):
        duplicate_detail.append("duplicate transaction_id + product_id fact key")
    # transaction_id is intentionally repeated in the line-level fact CSV; its
    # uniqueness is checked in the database transaction dimension below.
    connection = sqlite3.connect(DB_PATH)
    try:
        db_duplicate_transactions = connection.execute(
            "SELECT COUNT(*) - COUNT(DISTINCT transaction_id) FROM dim_transaction"
        ).fetchone()[0]
        if db_duplicate_transactions:
            duplicate_detail.append("duplicate dim_transaction.transaction_id")
        add_result(
            results,
            "no duplicate keys",
            not duplicate_detail,
            "; ".join(duplicate_detail) if duplicate_detail else "Product IDs, transaction dimension IDs, and transaction-product fact keys are unique.",
        )

        # Required headers and values must be present and nonblank.
        header_errors = []
        if not REQUIRED_PRODUCTS.issubset(product_headers):
            header_errors.append("products_clean.csv missing columns: " + ", ".join(sorted(REQUIRED_PRODUCTS - set(product_headers))))
        if not REQUIRED_FACT.issubset(fact_headers):
            header_errors.append("transactions_clean.csv missing columns: " + ", ".join(sorted(REQUIRED_FACT - set(fact_headers))))
        blank_products = sum(
            1 for row in products
            if any(not (row.get(column) or "").strip() for column in REQUIRED_PRODUCTS)
        )
        blank_facts = sum(
            1 for row in facts
            if any(not (row.get(column) or "").strip() for column in REQUIRED_FACT)
        )
        if blank_products:
            header_errors.append(f"{blank_products} product rows have blank required fields")
        if blank_facts:
            header_errors.append(f"{blank_facts} fact rows have blank required fields")
        add_result(
            results,
            "no missing required fields",
            not header_errors,
            "; ".join(header_errors) if header_errors else "Required columns exist and all required CSV values are populated.",
        )

        # Validate positive whole quantities, non-negative prices, and ISO dates.
        invalid = []
        for line_number, row in enumerate(facts, start=2):
            try:
                quantity = Decimal(row["quantity"])
                price = Decimal(row["unit_price"])
                if quantity <= 0 or quantity != quantity.to_integral_value():
                    invalid.append(f"line {line_number}: quantity must be a positive integer")
                if price < 0:
                    invalid.append(f"line {line_number}: unit_price must be non-negative")
                date.fromisoformat(row["transaction_date"])
            except (InvalidOperation, ValueError, KeyError) as exc:
                invalid.append(f"line {line_number}: invalid numeric/date value ({exc})")
        for line_number, row in enumerate(products, start=2):
            try:
                if Decimal(row["unit_price"]) < 0:
                    invalid.append(f"product row {line_number}: unit_price must be non-negative")
            except (InvalidOperation, ValueError, KeyError) as exc:
                invalid.append(f"product row {line_number}: invalid unit_price ({exc})")
        add_result(
            results,
            "valid value ranges",
            not invalid,
            "; ".join(invalid[:5]) if invalid else "Quantities are positive whole numbers, prices are non-negative, and dates are valid ISO dates.",
        )

        # Recompute Python revenue from CSV values, then compare with SQL fact total.
        python_total = sum(
            (Decimal(row["quantity"]) * Decimal(row["unit_price"]) for row in facts),
            Decimal("0"),
        )
        sql_total = Decimal(str(connection.execute("SELECT COALESCE(SUM(line_amount), 0) FROM fact_sales").fetchone()[0]))
        difference = abs(python_total - sql_total)
        add_result(
            results,
            "Python total equals SQL total",
            difference <= Decimal("0.01"),
            f"Python CSV revenue={python_total:.2f}; SQLite fact_sales revenue={sql_total:.2f}; difference={difference:.2f}.",
        )

        # Verify every fact row joins to all three required dimensions.
        unmatched = connection.execute(
            """SELECT COUNT(*)
               FROM fact_sales f
               LEFT JOIN dim_product p ON p.product_key = f.product_key
               LEFT JOIN dim_transaction t ON t.transaction_key = f.transaction_key
               LEFT JOIN dim_date d ON d.date_key = f.date_key
               WHERE p.product_key IS NULL OR t.transaction_key IS NULL OR d.date_key IS NULL"""
        ).fetchone()[0]
        fk_violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        fact_count = connection.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
        matched = unmatched == 0 and not fk_violations and fact_count == len(facts)
        detail = (
            f"{fact_count} fact rows checked; unmatched dimension rows={unmatched}; "
            f"foreign-key violations={len(fk_violations)}; cleaned CSV rows={len(facts)}."
        )
        add_result(results, "every fact row has matching dimensions", matched, detail)
    finally:
        connection.close()
    return results


def main() -> int:
    results = run_tests()
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_PATH.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["test_case", "status", "details"])
        writer.writeheader()
        writer.writerows(results)
    print(f"Test report saved to {REPORT_PATH}")
    return 0 if all(row["status"] == "PASS" for row in results) else 1


if __name__ == "__main__":
    sys.exit(main())
