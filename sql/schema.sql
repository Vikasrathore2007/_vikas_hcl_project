-- Star schema for the synthetic market basket analysis project.
-- SQL dialect: SQLite (3.31+ recommended).
-- Grain of fact_sales: one cleaned transaction-product line.


CREATE TABLE dim_product (
    product_key       INTEGER PRIMARY KEY,
    product_id        VARCHAR(20) NOT NULL UNIQUE,
    product_name      VARCHAR(120) NOT NULL,
    category          VARCHAR(80) NOT NULL,
    catalog_unit_price NUMERIC(10, 2) NOT NULL,
    CONSTRAINT ck_dim_product_id_nonblank CHECK (length(trim(product_id)) > 0),
    CONSTRAINT ck_dim_product_name_nonblank CHECK (length(trim(product_name)) > 0),
    CONSTRAINT ck_dim_product_category_nonblank CHECK (length(trim(category)) > 0),
    CONSTRAINT ck_dim_product_price_nonnegative CHECK (catalog_unit_price >= 0)
);

CREATE TABLE dim_transaction (
    transaction_key INTEGER PRIMARY KEY,
    transaction_id  VARCHAR(30) NOT NULL UNIQUE,
    CONSTRAINT ck_dim_transaction_id_nonblank CHECK (length(trim(transaction_id)) > 0)
);

CREATE TABLE dim_date (
    date_key       INTEGER PRIMARY KEY, -- YYYYMMDD, e.g. 20250101
    full_date      DATE NOT NULL UNIQUE,
    calendar_year  SMALLINT NOT NULL,
    quarter_number SMALLINT NOT NULL,
    month_number   SMALLINT NOT NULL,
    day_of_month   SMALLINT NOT NULL,
    CONSTRAINT ck_dim_date_key CHECK (
        date_key = CAST(strftime('%Y%m%d', full_date) AS INTEGER)
    ),
    CONSTRAINT ck_dim_date_year CHECK (calendar_year BETWEEN 1900 AND 9999),
    CONSTRAINT ck_dim_date_quarter CHECK (quarter_number BETWEEN 1 AND 4),
    CONSTRAINT ck_dim_date_month CHECK (month_number BETWEEN 1 AND 12),
    CONSTRAINT ck_dim_date_day CHECK (day_of_month BETWEEN 1 AND 31)
);

CREATE TABLE fact_sales (
    sales_line_key INTEGER PRIMARY KEY,
    transaction_key INTEGER NOT NULL,
    product_key     INTEGER NOT NULL,
    date_key        INTEGER NOT NULL,
    quantity        INTEGER NOT NULL,
    unit_price      NUMERIC(10, 2) NOT NULL,
    line_amount     NUMERIC(12, 2) GENERATED ALWAYS AS (quantity * unit_price) STORED,
    CONSTRAINT fk_fact_transaction FOREIGN KEY (transaction_key)
        REFERENCES dim_transaction (transaction_key),
    CONSTRAINT fk_fact_product FOREIGN KEY (product_key)
        REFERENCES dim_product (product_key),
    CONSTRAINT fk_fact_date FOREIGN KEY (date_key)
        REFERENCES dim_date (date_key),
    CONSTRAINT ck_fact_quantity_positive CHECK (quantity > 0),
    CONSTRAINT ck_fact_unit_price_nonnegative CHECK (unit_price >= 0),
    CONSTRAINT uq_fact_transaction_product UNIQUE (transaction_key, product_key)
);

CREATE INDEX ix_fact_product ON fact_sales (product_key);
CREATE INDEX ix_fact_date ON fact_sales (date_key);

-- Data loading notes:
-- 1. Load distinct products from products_clean.csv into dim_product.
-- 2. Load distinct transaction_id values from transactions_clean.csv into dim_transaction.
-- 3. Load distinct transaction_date values into dim_date, deriving date_key as YYYYMMDD
--    and the year, quarter, month, and day attributes from full_date.
-- 4. Load each transactions_clean.csv row into fact_sales by looking up the three keys.
-- 5. product_name in the transaction CSV is descriptive; product_key is resolved
--    through product_id in dim_product. Preserve transaction rows that cannot map
--    to a dimension in an exception report instead of discarding them.
-- Oracle differences: use NUMBER/VARCHAR2/DATE, GENERATED ... AS IDENTITY,
-- and adapt generated-column syntax for the target Oracle release. SQLite uses
-- INTEGER PRIMARY KEY for row IDs and stores ISO date strings as TEXT.
