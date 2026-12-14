# P13 — Power BI Report Layout

The current synthetic dataset includes product, date, quantity, and price fields. It does not include region, returns, or discounts. Visuals that need those fields are marked below and should be used only if the data is later extended.

## Page 1 — Overview

| Business question | Visual |
|---|---|
| How many baskets, units, products, and how much revenue? | Four Card visuals: Basket Count, Units Sold, Product Count, Revenue |
| How does revenue change over time? | Line chart: `DimDate[Year Month]` and Revenue |
| Which categories earn the most revenue? | Horizontal bar chart: category and Revenue |
| Which products appear in the most baskets? | Horizontal bar chart: product and Basket Count |

**Slicers:** date range, category, product.

## Page 2 — Region & Product

| Business question | Visual |
|---|---|
| Which regions have the highest revenue? | Map or bar chart: region and Revenue — requires region data |
| Which products sell most by units or revenue? | Bar chart: product and Units Sold or Revenue |
| Which categories lead within each region? | Matrix: region by category, with Revenue — requires region data |
| What product associations are strongest? | Table: product A, product B, support, confidence, lift — requires association-rule results |

**Slicers:** date, region (when available), category, product.

### Product drill-through

Create a **Product Details** page and add `DimProduct[product_name]` to the page’s **Drill-through** field well. Add cards for Revenue, Units Sold, and Basket Count, plus a monthly revenue line chart. From a product visual, right-click a product and select **Drill through → Product Details**.

## Page 3 — Returns & Discounts

| Business question | Visual |
|---|---|
| How many units or sales were returned? | Card: returned units or return rate — requires return records |
| Which products have the most returns? | Bar chart: product and returned units — requires return records |
| What discount was given, and how did sales respond? | Line and clustered column chart: discount amount/rate and revenue over time — requires discount data |
| Which categories have the highest return rate? | Bar chart: category and return rate — requires return data |

**Slicers:** date, category, product, return status, discount range (where available).

## Readable formatting

- Use a consistent light background with dark text, or dark background with light text.
- Use one main colour for revenue and a second accent for comparisons. Reserve red or orange for returns or warnings.
- Keep colour meanings consistent across all pages.
- Use clear titles and axis labels; format revenue consistently to two decimal places.
- Avoid crowded visuals and unnecessary 3D effects. Use readable text sizes and leave space between charts.
- Do not rely on colour alone to communicate status; include labels or icons where useful.
