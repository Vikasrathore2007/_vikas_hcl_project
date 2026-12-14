# P14 — Excel Power Query, Pivot Tables, and Dashboard

This workflow uses the project’s synthetic `transactions.csv` and `products.csv`. The transaction data includes deliberate duplicates, text variations, missing product names, invalid dates, invalid quantities, and unknown product IDs. The region field is not available, so a regional PivotTable cannot be built from the current data.

## 1. Import the CSV files with Power Query

1. Open a new Excel workbook and save it in the project folder, for example as `reports/Market_Basket_Excel.xlsx`.
2. Select **Data → Get Data → From File → From Text/CSV**.
3. Select `data/raw/transactions.csv`, then choose **Transform Data**.
4. In Power Query Editor, rename the query `Transactions_Raw`.
5. Repeat the import for `data/raw/products.csv`; rename the query `Products_Raw`.
6. In the Queries pane, right-click each raw query and choose **Reference**. Name the referenced queries `Transactions_Clean` and `Products_Clean`. Keep the raw queries unchanged as a source copy.

## 2. Clean the product catalog

In `Products_Clean`:

1. Set `product_id`, `product_name`, and `category` to **Text**; set `unit_price` to **Decimal Number**.
2. Select `product_id` and `product_name`, then choose **Transform → Format → Trim** and **Transform → Format → Clean**.
3. Select `product_id`, then choose **Home → Remove Rows → Remove Duplicates**. Check the removed rows first; product IDs should be unique.
4. Filter out blank `product_id` or `product_name` values and record how many rows were removed.

## 3. Clean the transaction lines

In `Transactions_Clean`:

1. Set `transaction_id`, `product_id`, and `product_name` to **Text**; set `transaction_date` to **Date**, `quantity` to **Whole Number**, and `unit_price` to **Decimal Number**.
2. Select `transaction_id`, `product_id`, and `product_name`; apply **Transform → Format → Trim** and **Clean**. Use **Replace Values** only for known text corrections; do not guess product IDs.
3. Select all columns and choose **Home → Remove Rows → Remove Duplicates** to remove exact duplicate lines. Record the number removed. The generated sample has eight exact duplicated transaction lines.
4. To standardize product names, select `product_id`, then choose **Home → Merge Queries** and match to `Products_Clean[product_id]**. Expand only `product_name` and `category`. Use the catalog name as the canonical product name. Remove the original transaction `product_name` after confirming the merge.
5. For date, quantity, or price conversion errors, select the affected column and use **Home → Keep Rows → Keep Errors** to review them. Then return to the main query, use **Replace Errors** only when the correct value is known. Otherwise use **Remove Errors** on a *referenced exception query* first, and preserve those rows on a separate `Transactions_Exceptions` sheet/query for review.
6. Filter invalid quantity values (`null`, 0, or negative) and missing transaction IDs. Keep excluded rows in an exceptions output rather than silently dropping them.
7. Check `product_id` values that did not match the catalog. Preserve these unmatched records in the exceptions output for review.
8. Select **Home → Close & Load To… → Table → New worksheet** for the cleaned queries. Load the exception query to a separate worksheet too.

> Keep a small cleaning log in a worksheet with columns `issue`, `rule_applied`, and `rows_affected`. Power Query’s applied steps show the transformations; the log records their impact.

## 4. Add analysis columns

In the cleaned transaction Excel table, add a `line_revenue` column with:

```excel
=[@quantity]*[@unit_price]
```

If the imported table is named `Transactions_Clean`, a month label can be added with:

```excel
=TEXT([@transaction_date],"yyyy-mm")
```

## 5. Build PivotTables

Select a cell in the cleaned transaction table, then choose **Insert → PivotTable → From Table/Range → New Worksheet**. Use the following field layouts.

| Business question | Rows | Values | Filters / columns |
|---|---|---|---|
| How much revenue and how many units by month? | `month` | Sum of `line_revenue`; Sum of `quantity` | `month` in chronological order |
| Which products are most often in baskets? | `product_name` | Distinct Count of `transaction_id` (enable **Add this data to the Data Model** when creating the PivotTable) | Sort descending by distinct count |
| Which categories earn the most revenue? | `category` | Sum of `line_revenue`; Sum of `quantity` | Sort descending by revenue |
| What are the top products by unit volume? | `product_name` | Sum of `quantity`; Sum of `line_revenue` | Use Value Filters → Top 10 if desired |
| What is the average basket value? | `transaction_id` | Sum of `line_revenue` | At grand total, divide total revenue by distinct basket count using a measure or formula |

**Product pair analysis:** a standard PivotTable does not calculate basket pairs cleanly. Use the project’s Python association-rule output (`data/results/03_pair_association_measures.csv`) if available, then import it as a separate table to display product A, product B, support, confidence, and lift.

## 6. Create the Dashboard worksheet

1. Add a worksheet named `Dashboard`.
2. Copy the key PivotTable charts onto it using **PivotTable Analyze → PivotChart**. Suggested layout:
   - KPI cells/cards: total revenue, baskets, units sold, average basket value.
   - Line chart: monthly revenue.
   - Bar chart: revenue by category.
   - Bar chart: top products by basket count or units.
3. Select a PivotTable, then choose **PivotTable Analyze → Insert Slicer**. Add `category` and `product_name` slicers.
4. Add a timeline for `transaction_date` using **PivotTable Analyze → Insert Timeline** if the date column is recognized as Date.
5. For each slicer/timeline, choose **Slicer → Report Connections** (or **PivotTable Connections**) and tick every PivotTable it should control.
6. Use **Data → Refresh All** after changing the source data.

## 7. Cross-check formulas

Use these formulas on a `Checks` worksheet. Adjust the table/column names if Excel assigned different names. These formulas use modern Excel structured references.

| Check | Formula | Expected comparison |
|---|---|---|
| Clean transaction line count | `=ROWS(Transactions_Clean[transaction_id])` | Compare with cleaned table row count. |
| Total units | `=SUM(Transactions_Clean[quantity])` | Compare with PivotTable grand total for quantity. |
| Total revenue | `=SUMPRODUCT(Transactions_Clean[quantity],Transactions_Clean[unit_price])` | Compare with PivotTable grand total for line revenue. |
| Distinct baskets (Excel 365) | `=COUNTA(UNIQUE(Transactions_Clean[transaction_id]))` | Compare with distinct basket count in the Data Model/PivotTable. |
| Average basket value | `=SUMPRODUCT(Transactions_Clean[quantity],Transactions_Clean[unit_price])/COUNTA(UNIQUE(Transactions_Clean[transaction_id]))` | Compare with total revenue divided by distinct baskets. |
| Missing transaction IDs | `=COUNTBLANK(Transactions_Clean[transaction_id])` | Should be zero in the analysis table. |
| Non-positive quantities | `=COUNTIF(Transactions_Clean[quantity],"<=0")` | Should be zero in the analysis table; review exceptions separately. |
| Unmatched product IDs | `=COUNTIF(Transactions_Clean[category],"")` | Should be zero after matching the catalog; investigate blanks. |

## 8. Readable formatting

- Use consistent number formats: revenue to two decimal places, counts as whole numbers, and dates consistently.
- Use one main colour for revenue and one accent for comparisons; keep meanings consistent.
- Give every chart a descriptive title and axis labels.
- Avoid 3D charts, excessive colours, and crowded labels.
- Add a dashboard note that results describe synthetic data. The current dataset has no region, returns, or discount columns.
