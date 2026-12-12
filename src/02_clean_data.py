"""Clean the synthetic market basket CSVs and record every affected row.

Run from the project root:
    python src/02_clean_data.py

Inputs:  data/raw/products.csv, data/raw/transactions.csv
Outputs: data/clean/products_clean.csv, data/clean/transactions_clean.csv,
         data/clean/transactions_exceptions.csv,
         data/clean/data_quality_log.csv

Rows that cannot be safely used are written to the exceptions file with a
reason. They are not silently dropped. The row counts in the log count rows
affected by each rule (a row can be counted under more than one issue).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"


def add_log(log: list[dict[str, object]], issue: str, rule: str, count: int) -> None:
    """Add one audit entry, including zero counts for checks that found none."""
    log.append({"issue": issue, "rule_applied": rule, "rows_affected": int(count)})


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    products_path = RAW_DIR / "products.csv"
    transactions_path = RAW_DIR / "transactions.csv"
    if not products_path.exists() or not transactions_path.exists():
        missing = [str(path) for path in (products_path, transactions_path) if not path.exists()]
        raise FileNotFoundError("Missing input file(s): " + ", ".join(missing))

    products = pd.read_csv(products_path, dtype={"product_id": "string", "product_name": "string", "category": "string"})
    transactions = pd.read_csv(
        transactions_path,
        dtype={"transaction_id": "string", "product_id": "string", "product_name": "string"},
        keep_default_na=True,
    )
    log: list[dict[str, object]] = []

    # Normalize catalog text and numeric fields; catalog rows are retained.
    product_name_original = products["product_name"].fillna("")
    products["product_name"] = product_name_original.str.strip().str.replace(r"\s+", " ", regex=True)
    products["category"] = products["category"].fillna("").str.strip().str.replace(r"\s+", " ", regex=True)
    products["unit_price"] = pd.to_numeric(products["unit_price"], errors="coerce")
    log.append({"issue": "catalog text normalization", "rule_applied": "Trim outer whitespace and collapse repeated spaces in product_name and category.", "rows_affected": int((products["product_name"] != product_name_original).sum())})
    catalog_duplicate = products.duplicated(subset=["product_id"], keep="first")
    add_log(log, "duplicate catalog IDs", "Keep the first catalog row per product_id; write duplicate catalog rows to the exceptions file.", catalog_duplicate.sum())
    products_exceptions = products.loc[catalog_duplicate].copy()
    if not products_exceptions.empty:
        products_exceptions["exception_reason"] = "duplicate product_id in catalog"
    products = products.loc[~catalog_duplicate].copy()

    # Keep a copy of raw values for validation and audit counts.
    tx = transactions.copy()
    for column in ("transaction_id", "product_id", "product_name"):
        tx[column] = tx[column].fillna("").astype("string")
    tx["_source_row"] = range(2, len(tx) + 2)  # CSV line number, including header.

    # Exact duplicate records are not separate purchases in this synthetic file.
    duplicate_mask = tx.duplicated(subset=list(transactions.columns), keep="first")
    duplicate_rows = tx.loc[duplicate_mask].copy()
    add_log(log, "exact duplicate transaction rows", "Keep the first identical transaction line; move repeated copies to the exceptions file.", duplicate_mask.sum())
    if not duplicate_rows.empty:
        duplicate_rows["exception_reason"] = "exact duplicate transaction row"
    tx = tx.loc[~duplicate_mask].copy()

    # Normalize text formatting and use product_id as the authoritative product key.
    raw_names = tx["product_name"].copy()
    tx["product_name"] = raw_names.str.strip().str.replace(r"\s+", " ", regex=True)
    text_format_mask = tx["product_name"].fillna("") != raw_names.fillna("")
    add_log(log, "product-name whitespace", "Trim outer whitespace and collapse repeated internal spaces.", text_format_mask.sum())

    catalog_names = products.set_index("product_id")["product_name"].to_dict()
    known_product = tx["product_id"].isin(catalog_names)
    canonical_names = tx["product_id"].map(catalog_names).astype("string")
    noncanonical_case = known_product & tx["product_name"].str.casefold().ne(canonical_names.str.casefold())
    # For IDs in the catalog, catalog labels replace blank, misspelled or differently cased labels.
    tx.loc[known_product, "product_name"] = canonical_names.loc[known_product]
    add_log(log, "product-name standardization", "For known product IDs, replace blank or variant names with the canonical catalog product_name.", int((known_product & (raw_names.str.strip().eq("") | noncanonical_case | text_format_mask)).sum()))

    blank_required = tx["transaction_id"].str.strip().eq("") | tx["product_id"].str.strip().eq("")
    missing_name_unknown_id = tx["product_name"].str.strip().eq("") & ~known_product
    invalid_product_id = ~known_product
    # For valid catalog IDs, blank names are safely recoverable; unknown IDs are not.
    missing_name_count = int((raw_names.fillna("").str.strip().eq("")).sum())
    add_log(log, "missing product name", "Fill from the catalog when product_id is known; otherwise preserve the row as an exception.", missing_name_count)
    add_log(log, "unknown product ID", "Keep the source row in the exceptions file because no catalog product can safely be assigned.", invalid_product_id.sum())

    # Parse date and numeric values. Invalid values are preserved in the exceptions file.
    parsed_dates = pd.to_datetime(tx["transaction_date"], errors="coerce", format="mixed")
    invalid_date = parsed_dates.isna()
    add_log(log, "invalid or missing transaction date", "Parse as a date; preserve rows with invalid or missing dates in the exceptions file.", invalid_date.sum())
    tx["transaction_date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    tx["quantity"] = pd.to_numeric(tx["quantity"], errors="coerce")
    invalid_quantity = tx["quantity"].isna() | tx["quantity"].le(0) | tx["quantity"].mod(1).ne(0)
    add_log(log, "invalid quantity", "Require a positive whole-number quantity; preserve invalid rows in the exceptions file.", invalid_quantity.sum())
    tx["quantity"] = tx["quantity"].astype("Int64")

    tx["unit_price"] = pd.to_numeric(tx["unit_price"], errors="coerce")
    invalid_price = tx["unit_price"].isna() | tx["unit_price"].lt(0)
    add_log(log, "invalid unit price", "Require a numeric non-negative unit price; preserve invalid rows in the exceptions file.", invalid_price.sum())

    # Assemble row-level reasons; a row can have multiple reasons, while the log counts each rule independently.
    reasons = pd.Series("", index=tx.index, dtype="string")
    checks = [
        (blank_required, "missing transaction_id or product_id"),
        (missing_name_unknown_id, "missing product_name and unknown product_id"),
        (invalid_product_id, "product_id not found in catalog"),
        (invalid_date, "invalid or missing transaction_date"),
        (invalid_quantity, "quantity is missing, non-integer, zero, or negative"),
        (invalid_price, "unit_price is missing, non-numeric, or negative"),
    ]
    invalid_any = pd.Series(False, index=tx.index)
    for mask, reason in checks:
        mask = mask.fillna(False)
        invalid_any |= mask
        reasons.loc[mask] = reasons.loc[mask].where(reasons.loc[mask].eq(""), reasons.loc[mask] + "; ") + reason

    exceptions = tx.loc[invalid_any].copy()
    exceptions["exception_reason"] = reasons.loc[invalid_any]
    usable = tx.loc[~invalid_any].copy()
    usable = usable.drop(columns=["_source_row"])
    exceptions = exceptions.drop(columns=["_source_row"])

    # Restore a stable business-friendly field order and data representation.
    transaction_columns = list(transactions.columns)
    usable = usable[transaction_columns]
    log_frame = pd.DataFrame(log, columns=["issue", "rule_applied", "rows_affected"])

    products.to_csv(CLEAN_DIR / "products_clean.csv", index=False)
    usable.to_csv(CLEAN_DIR / "transactions_clean.csv", index=False, date_format="%Y-%m-%d")
    exceptions.to_csv(CLEAN_DIR / "transactions_exceptions.csv", index=False)
    log_frame.to_csv(CLEAN_DIR / "data_quality_log.csv", index=False)

    if not products_exceptions.empty:
        products_exceptions.to_csv(CLEAN_DIR / "products_exceptions.csv", index=False)

    print(f"Input transaction rows: {len(transactions)}")
    print(f"Clean transaction rows: {len(usable)}")
    print(f"Transaction rows preserved for review: {len(exceptions)}")
    print(f"Quality log: {CLEAN_DIR / 'data_quality_log.csv'}")


if __name__ == "__main__":
    main()
