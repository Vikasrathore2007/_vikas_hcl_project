-- Business questions answered by these SQLite queries:
-- 1. Which products sell most often and how many units are sold?
-- 2. Which product pairs appear together in the most baskets?
-- 3. What is the support, confidence and lift for each pairwise association?
-- 4. Which categories contribute the most sales value?
-- 5. How does monthly sales value compare across the dataset?
-- 6. Which products have high unit volume but relatively low revenue?
-- 7. How does monthly revenue change from the previous month?
--
-- Each statement is separated by a line containing exactly: -- QUERY: name
-- Oracle differences: SQLite uses date expressions such as strftime(), LIMIT,
-- and TEXT date keys. In Oracle, use TO_CHAR(date, 'YYYY-MM'), FETCH FIRST n
-- ROWS ONLY, and DATE/NUMBER/VARCHAR2 types. LAG is available in both.

-- QUERY: 01_top_products
SELECT p.product_id, p.product_name,
       SUM(f.quantity) AS units_sold,
       COUNT(DISTINCT f.transaction_key) AS baskets,
       ROUND(SUM(f.line_amount), 2) AS sales_value
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_id, p.product_name
ORDER BY units_sold DESC, p.product_name
LIMIT 10;

-- QUERY: 02_frequent_product_pairs
SELECT p1.product_name AS product_a,
       p2.product_name AS product_b,
       COUNT(DISTINCT f1.transaction_key) AS baskets_together
FROM fact_sales f1
JOIN fact_sales f2
  ON f1.transaction_key = f2.transaction_key
 AND f1.product_key < f2.product_key
JOIN dim_product p1 ON p1.product_key = f1.product_key
JOIN dim_product p2 ON p2.product_key = f2.product_key
GROUP BY p1.product_name, p2.product_name
ORDER BY baskets_together DESC, product_a, product_b
LIMIT 20;

-- QUERY: 03_pair_association_measures
WITH basket_count AS (
    SELECT COUNT(*) AS total_baskets FROM dim_transaction
),
product_counts AS (
    SELECT product_key, COUNT(DISTINCT transaction_key) AS item_baskets
    FROM fact_sales GROUP BY product_key
),
pair_counts AS (
    SELECT f1.product_key AS product_a_key,
           f2.product_key AS product_b_key,
           COUNT(DISTINCT f1.transaction_key) AS pair_baskets
    FROM fact_sales f1
    JOIN fact_sales f2
      ON f1.transaction_key = f2.transaction_key
     AND f1.product_key < f2.product_key
    GROUP BY f1.product_key, f2.product_key
)
SELECT pa.product_name AS product_a,
       pb.product_name AS product_b,
       pc.pair_baskets,
       ROUND(1.0 * pc.pair_baskets / bc.total_baskets, 4) AS support,
       ROUND(1.0 * pc.pair_baskets / ca.item_baskets, 4) AS confidence_a_to_b,
       ROUND((1.0 * pc.pair_baskets * bc.total_baskets) /
             (ca.item_baskets * cb.item_baskets), 4) AS lift
FROM pair_counts pc
JOIN product_counts ca ON ca.product_key = pc.product_a_key
JOIN product_counts cb ON cb.product_key = pc.product_b_key
JOIN dim_product pa ON pa.product_key = pc.product_a_key
JOIN dim_product pb ON pb.product_key = pc.product_b_key
CROSS JOIN basket_count bc
ORDER BY lift DESC, support DESC, product_a, product_b
LIMIT 50;

-- QUERY: 04_category_sales
SELECT p.category,
       SUM(f.quantity) AS units_sold,
       COUNT(DISTINCT f.transaction_key) AS baskets,
       ROUND(SUM(f.line_amount), 2) AS sales_value
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.category
ORDER BY sales_value DESC;

-- QUERY: 05_monthly_sales_trend
SELECT d.calendar_year,
       d.month_number,
       strftime('%Y-%m', d.full_date) AS year_month,
       COUNT(DISTINCT f.transaction_key) AS baskets,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.line_amount), 2) AS sales_value
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.calendar_year, d.month_number, year_month
ORDER BY d.calendar_year, d.month_number;

-- QUERY: 06_product_volume_revenue_segments
SELECT p.product_name,
       p.category,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.line_amount), 2) AS sales_value,
       CASE
         WHEN SUM(f.quantity) >= 100 THEN 'High volume'
         WHEN SUM(f.quantity) >= 50 THEN 'Medium volume'
         ELSE 'Low volume'
       END AS volume_segment
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_key, p.product_name, p.category
ORDER BY units_sold DESC;

-- QUERY: 07_month_over_month_revenue
WITH monthly AS (
    SELECT d.calendar_year,
           d.month_number,
           strftime('%Y-%m', d.full_date) AS year_month,
           ROUND(SUM(f.line_amount), 2) AS sales_value
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.calendar_year, d.month_number, year_month
),
with_previous AS (
    SELECT year_month, sales_value,
           LAG(sales_value) OVER (ORDER BY calendar_year, month_number) AS previous_month_sales
    FROM monthly
)
SELECT year_month, sales_value, previous_month_sales,
       ROUND(sales_value - previous_month_sales, 2) AS change_amount,
       ROUND(100.0 * (sales_value - previous_month_sales) /
             NULLIF(previous_month_sales, 0), 2) AS change_percent
FROM with_previous
ORDER BY year_month;
