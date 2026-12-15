# P12 — Power BI Data Model

This guide loads the cleaned CSV files, builds a star schema, marks a date table, and adds DAX measures.

## 1. Load the cleaned CSV files

1. Open Power BI Desktop and choose **Blank report**.
2. Select **Home → Get data → Text/CSV**.
3. Browse to the project `data/clean` folder and select `products_clean.csv`.
4. In the CSV preview, choose **Transform Data**.
5. In Power Query, rename the query to `DimProduct`. Check that `product_id`, `product_name`, `category`, and `unit_price` have suitable types. Keep all rows and columns.
6. Select **Home → Close & Apply**.
7. Import `transactions_clean.csv` using **Home → Get data → Text/CSV → Transform Data**. Keep this as the fact table and name it `transactions_clean`.
8. Set `transaction_id` and `product_id` to **Text**, `transaction_date` to **Date**, `quantity` to **Whole Number**, and `unit_price` to **Decimal Number**. Do not remove these columns.
9. Select **Home → Close & Apply**.

## 2. Create the transaction dimension

1. Choose **Home → Transform data** to open Power Query.
2. In the Queries list, right-click `transactions_clean` and choose **Reference**. This creates a new query while leaving the fact table unchanged.
3. Rename the new query to `DimTransactions_clean` (or `DimTransaction`).
4. In this referenced query only, select `transaction_id`, then choose **Home → Remove Columns → Remove Other Columns**.
5. Select `transaction_id`, then choose **Home → Remove Rows → Remove Duplicates**.
6. Choose **Home → Close & Apply**.

The original `transactions_clean` table retains `transaction_date`, `product_id`, quantity, and price for measures and relationships.

## 3. Create the date dimension with DAX

1. In Power BI Desktop (not Power Query), choose **Modeling → New table** from the top ribbon. The right-click menu on a table is not where **New table** is located.
2. Paste this formula into the DAX formula bar. If your fact table has a different name, replace `transactions_clean` with the exact name shown in the Data pane.

```DAX
DimDate =
ADDCOLUMNS(
    CALENDAR(
        MIN(transactions_clean[transaction_date]),
        MAX(transactions_clean[transaction_date])
    ),
    "Year", YEAR([Date]),
    "Month Number", MONTH([Date]),
    "Month", FORMAT([Date], "MMM"),
    "Year Month", FORMAT([Date], "YYYY-MM"),
    "Quarter", "Q" & FORMAT([Date], "Q")
)
```

3. Press **Enter**. `DimDate` should appear in the Data pane with a `Date` column.
4. In Model view, select `DimDate`, then choose **Table tools → Mark as date table → Mark as date table**. Select `DimDate[Date]` as the date column.
5. Select `DimDate[Month]`, then choose **Column tools → Sort by column → Month Number**. Use `Year Month` for charts spanning multiple years.

## 4. Set up star-schema relationships

Open **Model view** using the diagram icon on the left. Drag each dimension key onto the matching fact-table field. For each relationship, use **One-to-many (1:*)**, **Single** cross-filter direction, and **Active**.

| One side (dimension) | Many side (fact) |
|---|---|
| `DimProduct[product_id]` | `transactions_clean[product_id]` |
| `DimDate[Date]` | `transactions_clean[transaction_date]` |
| `DimTransactions_clean[transaction_id]` (or `DimTransaction[transaction_id]`) | `transactions_clean[transaction_id]` |

The dimension tables should show `1` on their side of the relationship and `*` beside `transactions_clean`. If Power BI rejects a relationship, check matching data types and unique key values on the dimension side.

## 5. Add DAX measures

Select the `transactions_clean` table in the Data pane, then choose **Modeling → New measure** for each formula. Press **Enter** after each measure.

```DAX
Basket Count =
DISTINCTCOUNT(transactions_clean[transaction_id])
```
Counts distinct baskets in the current filter context.

```DAX
Units Sold =
SUM(transactions_clean[quantity])
```
Adds quantities from the visible transaction lines.

```DAX
Revenue =
SUMX(
    transactions_clean,
    transactions_clean[quantity] * transactions_clean[unit_price]
)
```
Multiplies quantity by unit price for each line and adds the results.

```DAX
Average Basket Value =
DIVIDE([Revenue], [Basket Count], 0)
```
Divides revenue by the number of distinct baskets.

```DAX
Average Units per Basket =
DIVIDE([Units Sold], [Basket Count], 0)
```
Divides units sold by the number of distinct baskets.

```DAX
Product Count =
DISTINCTCOUNT(transactions_clean[product_id])
```
Counts distinct products in the current filter context.

Format **Revenue** and **Average Basket Value** as decimal or currency using **Measure tools → Format**.

> The synthetic dataset contains no region field, so a regional slicer or comparison needs additional region data.
