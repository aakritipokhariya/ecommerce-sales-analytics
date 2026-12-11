# Interview prep: questions you'll likely get about this project

**"Walk me through the project."**
I took the Superstore dataset (about 10,000 order lines over 4 years) and built a pipeline that downloads it, cleans it in Pandas, splits it into a star schema and loads it into MySQL. I wrote 15 SQL queries for KPIs and trends, then built dashboards in Excel, Power BI and a small web page, all using the same KPI definitions. The main finding: discounts above 20% lose money. They explain why Tables, Bookcases and cities like Philadelphia and Houston are unprofitable, even though overall revenue grew 51%.

**"What data quality issues did you find?"**
One exact duplicate line; 449 ZIP codes that lost their leading zero because Excel stored them as numbers; 32 product IDs with two different names; and 57 city names shared by several states. So "Springfield" alone isn't a unique city, and I filter on city + state. I also check that dates, quantities and discounts are valid and that order-level fields are the same on every line of an order. The pipeline stops if a check fails.

**"How did you define your KPIs?"**
Revenue = sum of sales (already after discount). Profit is from the dataset. Orders and customers are distinct counts, because one order has several lines. Return rate = returned orders ÷ orders, since Superstore records returns per order, not per item. The definitions are in one Python module, and the SQL, DAX, Excel and web versions are tested to give the same numbers.

**"Why distinct counts? How did you do that in Excel?"**
COUNT on order lines would give 9,993 "orders" instead of 5,009. In SQL and DAX I used COUNT DISTINCT / DISTINCTCOUNT. In Excel I gave each order a whole-number id and used `SUM(--(FREQUENCY(IF(filters, id), bins)>0))`, which counts distinct values under any filter combination.

**"Which SQL features did you use?"**
CTEs; window functions: LAG for year-over-year and month-over-month growth, a 3-row moving average, RANK and DENSE_RANK for top-N per category, NTILE(4) for customer value tiers, `SUM(SUM(x)) OVER ()` for share of total; a view joining the star schema; CASE for discount bands; HAVING.

**"Why a star schema?"**
Each fact (an order line) is stored once, and descriptive data lives in dimension tables (customers, products, orders/locations). Power BI relationships are simple many-to-one joins, and slicers filter cleanly.

**"What would you recommend to the business?"**
1. Cap discounts at 20% unless a promotion is meant to lose money: 21%+ discounts lost about $135K.
2. Review Tables and Bookcases pricing, or stop discounting them.
3. Look into why West-region orders are returned almost 4× as often as other regions (11.7% vs about 3%): product mix, carrier or order accuracy.
4. Plan stock and campaigns from August for the Sep–Dec peak (43% of revenue).
5. Look at the 155 customers with negative lifetime profit: their average discount is 24%, against 14% for profitable customers.

**"How do you know your numbers are right?"**
Four independent implementations (Pandas, SQL, Excel formulas, DAX) give the same totals, and 9 pytest tests check keys, nulls, value ranges and the KPI totals. They run automatically on GitHub on every push.

**"Is this real data?"**
It's Tableau's public Sample Superstore dataset, the standard practice dataset for BI work. It represents a fictional company, so I describe it as a public dataset, not as client data.
