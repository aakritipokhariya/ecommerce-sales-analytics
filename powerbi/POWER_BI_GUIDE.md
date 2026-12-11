# Power BI dashboard

## Ready-made report
Open **`powerbi/SalesDashboard.pbip`** in Power BI Desktop. It's a Power BI *project* (text files that work well with Git) with:
- the data model: 6 tables loaded from `data/processed/`, 5 relationships, a date table and 14 DAX measures (in `_Measures`)
- 3 report pages: **Sales Overview**, **Customers & Regions**, **Products & Discounts**, each with synced slicers for city, category, year, month and customer

If your project folder isn't `C:\Users\s\Documents\ecommerce-sales-analytics`, change the path once:
**Home → Transform data → Edit parameters → DataFolder** → your `...\data\processed\` folder (keep the trailing `\`) → **Refresh**.

How it was built (so you can explain it): `powerbi/build_tmdl.py` writes the model as a TMDL script (pasted into Power BI's **TMDL view** and applied), and `powerbi/build_report.py` writes the report pages in Power BI's PBIR format.

---

# Building it yourself, step by step (good practice for interviews)

You'll build a 3-page report with slicers for **City, Category, Month and Customer**, as described on your resume. Plan about 2 hours the first time. Run `python run_pipeline.py` first so `data/processed/` exists.

---

## Step 1: Load the tables
**Home → Get data → Text/CSV**, and load each file from `data/processed/`:

`customers.csv` · `products.csv` · `orders.csv` · `order_items.csv` · `regional_managers.csv`

Click **Transform Data** (Power Query) and check the column types:

| Table | Column | Type |
|---|---|---|
| orders | order_date, ship_date | Date |
| orders | postal_code | **Text** (keeps the leading zero, e.g. 05401) |
| orders | is_returned, days_to_ship | Whole number |
| order_items | sales, profit, cost, discount | Decimal number |
| order_items | quantity, row_id | Whole number |

Rename `order_items` to **Sales** (it's the fact table). **Close & Apply**.

## Step 2: Date table
**Modeling → New table**:
```DAX
DimDate =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2014, 1, 1 ), DATE ( 2017, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Month No", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "Year-Month", FORMAT ( [Date], "YYYY-MM" ),
    "Quarter", "Q" & QUARTER ( [Date] )
)
```
Select `Month` → **Column tools → Sort by column → Month No**. Right-click DimDate → **Mark as date table** → Date.

## Step 3: Relationships (Model view)
All **many-to-one, single direction**. Power BI may create some itself; check each one:

| From (many) | To (one) |
|---|---|
| Sales[order_id] | orders[order_id] |
| Sales[product_id] | products[product_id] |
| orders[customer_id] | customers[customer_id] |
| orders[region] | regional_managers[region] |
| orders[order_date] | DimDate[Date] |

Filters then flow customers → orders → Sales, DimDate → orders → Sales, and products → Sales, so every slicer filters every measure.

## Step 4: Calculated columns on Sales
```DAX
Customer ID = RELATED ( orders[customer_id] )

Discount Band =
SWITCH (
    TRUE (),
    Sales[discount] = 0, "1. None",
    Sales[discount] <= 0.2, "2. 1-20%",
    Sales[discount] <= 0.4, "3. 21-40%",
    "4. Over 40%"
)
```

## Step 5: Measures
**Home → Enter data** → name the empty table `_Measures` → **Load**. Select it, then **New measure** for each:

```DAX
Revenue = SUM ( Sales[sales] )

Profit = SUM ( Sales[profit] )

Profit Margin % = DIVIDE ( [Profit], [Revenue] )

Orders = DISTINCTCOUNT ( Sales[order_id] )

Customers = DISTINCTCOUNT ( Sales[Customer ID] )

Units Sold = SUM ( Sales[quantity] )

Avg Order Value = DIVIDE ( [Revenue], [Orders] )

Returned Orders = CALCULATE ( [Orders], orders[is_returned] = 1 )

Return Rate % = DIVIDE ( [Returned Orders], [Orders] )

Revenue LY = CALCULATE ( [Revenue], SAMEPERIODLASTYEAR ( DimDate[Date] ) )

Revenue YoY % = DIVIDE ( [Revenue] - [Revenue LY], [Revenue LY] )

Profit LY = CALCULATE ( [Profit], SAMEPERIODLASTYEAR ( DimDate[Date] ) )

Profit YoY % = DIVIDE ( [Profit] - [Profit LY], [Profit LY] )
```
Formats: Revenue, Profit and AOV → Currency `$`, 0 decimals (AOV 2). The `%` measures → Percentage, 1 decimal.

### Check your numbers (no filters selected)
They must match Python, SQL, Excel and the web dashboard:

| Measure | Expected |
|---|---|
| Revenue | $2,296,919 |
| Profit | $286,409 |
| Profit Margin % | 12.5% |
| Orders | 5,009 |
| Customers | 793 |
| Avg Order Value | $458.56 |
| Return Rate % | 5.9% |

If Customers shows a bigger number, the `Customer ID` column is missing. If Orders is 9,993, you used COUNT instead of DISTINCTCOUNT.

## Step 6: Build the pages

### Slicers (build once on page 1, then sync)
- **City**: `orders[city_state]`. Style: Dropdown, and turn on *Search* (Format → Slicer settings → Options).
- **Category**: `products[category]`. Style: Tile.
- **Month**: `DimDate[Month]`. Style: Dropdown. Add a **Year** slicer with `DimDate[Year]` too.
- **Customer**: `customers[customer_name]`. Dropdown with search.

Then **View → Sync slicers** and tick pages 2 and 3 for each slicer.

### Page 1: Sales Overview
- **Cards** (or the new *Card (new)* visual): Revenue, Profit, Profit Margin %, Orders, Customers, Avg Order Value, Return Rate %
- **Line chart**: X = DimDate[Year-Month], Y = Revenue and Profit
- **Clustered bar**: Y = products[category], X = Revenue, Tooltips = Profit Margin %
- **Map**: Location = orders[city_state], Bubble size = Revenue (set `city_state` → *Data category: City*)
- **Card**: Revenue YoY % (shows when one year is selected)

### Page 2: Customers & Regions
- **Table**: customers[customer_name], customers[segment], Orders, Revenue, Profit. Filter pane → customer_name → *Top N* → Top 10 by Revenue.
- **Clustered column**: customers[segment] vs Revenue and Customers
- **Bar**: orders[region] vs Return Rate %, with regional_managers[regional_manager] in Tooltips
- **Line**: DimDate[Year] vs Customers

### Page 3: Products & Discounts
- **Matrix**: rows = products[category] → products[sub_category], values = Revenue, Profit, Profit Margin %. Conditional formatting on Profit: background color, red for negatives.
- **Column chart**: Sales[Discount Band] vs Profit Margin % (shows that discounts above 20% lose money)
- **Bar**: Top 10 cities by Profit, *ascending* (the money-losing cities)
- **Scatter**: products[sub_category] as Values, X = average Sales[discount], Y = Profit Margin %

## Step 7: Polish
- **View → Themes** → choose one clean theme; use at most 3–4 colors.
- Add a title text box on each page and a small note: "Data: Sample Superstore, 2014–2017".
- **Insert → Buttons → Navigator → Page navigator** for page tabs.
- **Format → Edit interactions**: make sure clicking a category bar filters the other visuals.
- Save as `powerbi/sales_dashboard.pbix`.
- Screenshot each page (Windows: **Win + Shift + S**) into `images/powerbi_overview.png`, `images/powerbi_customers.png` and `images/powerbi_products.png`.

## Step 8 (optional): Publish online
Power BI's *Publish to web* needs a work or school account and an admin setting, so most students can't use it. Use the **GitHub Pages web dashboard** in this repo as your public live link, and add the Power BI screenshots and `.pbix` to GitHub.
