# E-Commerce Customer & Sales Analytics

![tests](https://github.com/aakritipokhariya/ecommerce-sales-analytics/actions/workflows/tests.yml/badge.svg)

**Live dashboard: https://aakritipokhariya.github.io/ecommerce-sales-analytics/dashboard/**

End-to-end analysis of 4 years of online orders (Tableau **Sample – Superstore**, a public dataset: 9,994 order lines, 5,009 orders, 793 customers, 531 US cities, 2014–2017).
Raw data is cleaned in **Python**, modelled and analysed in **MySQL**, and presented in **Excel**, **Power BI** and an interactive **web dashboard**. One command rebuilds everything.

![Web dashboard](images/web_dashboard.png)

## Headline KPIs

| KPI | Value |
|---|---|
| Revenue | $2.30M |
| Profit | $286K (12.5% margin) |
| Orders | 5,009 |
| Customers | 793 |
| Avg order value | $458.56 |
| Return rate | 5.9% of orders |
| Revenue growth 2014 → 2017 | +51% (profit +89%) |

## Key findings
1. **Deep discounts destroy profit.** Order lines with 21–40% discount run at a –15% margin, and above 40% at –77%. Capping discounts at 20% is the single biggest profit lever.
2. **Tables and Bookcases lose money** (–$17.7K and –$3.5K). Their average discounts are 26% and 21%, and Furniture as a whole makes only a 2.5% margin.
3. **Big cities losing money:** Philadelphia (–$13.8K), Houston (–$10.2K), San Antonio and Chicago, all with 33–38% average discounts.
4. **The West has a return problem:** 11.7% of West orders are returned, against about 3% in every other region.
5. **Year-end season:** September, November and December bring in 43% of revenue.
6. **Loyal but uneven customers:** 98% of customers order more than once and the top 25% bring in 55% of revenue, but 155 customers (including the #1 spender) have negative lifetime profit.

## Data cleaning (Python)
Full log in [`data/processed/cleaning_report.md`](data/processed/cleaning_report.md):
- Removed 1 exact duplicate order line
- Restored leading zeros on 449 ZIP codes (05401, not 5401) that were stored as numbers
- Standardised names for 32 product IDs that had more than one product name
- Found 57 city names that exist in more than one state (e.g. Springfield) and added a `city_state` key so city filters aren't mixed up
- Validated dates, quantities, discounts and order-level consistency (the pipeline stops if a check fails)
- Split the flat sheet into a star schema: `customers`, `products`, `orders`, `order_items`, `returns`, `regional_managers`

## Project structure
```
ecommerce-sales-analytics/
├── run_pipeline.py            # one command: download → clean → KPIs → Excel → dashboard → notebook (→ MySQL)
├── run_project.bat            # Windows: double-click to set up and run everything
├── load_mysql.bat             # Windows: load MySQL and run the SQL analysis
├── src/
│   ├── download_data.py       # fetches the dataset
│   ├── clean.py               # cleaning + star schema + cleaning report
│   ├── kpis.py                # KPI definitions shared by everything
│   ├── load_mysql.py          # creates the database, loads tables, runs the SQL analysis
│   ├── build_excel.py         # formula-driven Excel dashboard
│   ├── build_dashboard_data.py
│   └── build_notebook.py
├── sql/
│   ├── 01_schema.sql          # tables, keys, indexes, analysis view
│   └── 02_kpi_analysis.sql    # 15 queries: CTEs, window functions, YoY, cohorts, NTILE tiers
├── notebooks/sales_analysis.ipynb
├── excel/sales_kpi_dashboard.xlsx
├── dashboard/                 # static web dashboard (deployed to GitHub Pages)
├── powerbi/                   # SalesDashboard.pbip (Power BI project) + build scripts + guide
├── tests/test_pipeline.py     # data-quality and KPI tests (pytest)
├── data/processed/            # clean tables (data/raw/ is downloaded, not committed)
├── docs/                      # Windows setup and GitHub guides
└── images/
```

## How to run
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

python run_pipeline.py          # everything except MySQL
pytest -q                       # 9 data-quality / KPI tests

set MYSQL_PASSWORD=yourpassword # PowerShell: $env:MYSQL_PASSWORD="yourpassword"
python -m src.load_mysql --run-queries
```
Step-by-step Windows instructions: [`docs/SETUP_WINDOWS.md`](docs/SETUP_WINDOWS.md).

## KPI definitions
| KPI | Definition |
|---|---|
| Revenue | `SUM(sales)` (sales are after discount) |
| Profit | `SUM(profit)` |
| Profit margin | Profit ÷ Revenue |
| Orders | distinct `order_id` |
| Customers | distinct `customer_id` |
| Avg order value | Revenue ÷ Orders |
| Return rate | returned orders ÷ orders |

The same definitions are used in `src/kpis.py`, the SQL queries, the Excel formulas, the DAX measures and the web dashboard. The tests check that they agree.

## SQL highlights
CTEs · window functions (`LAG`, `RANK`, `DENSE_RANK`, `NTILE`, moving averages, `SUM() OVER ()`) · a reporting view over a star schema · year-over-year growth · seasonality · discount-band profitability · customer value tiers · new customers by first-purchase year.

## Dashboards
- **Web** ([live](https://aakritipokhariya.github.io/ecommerce-sales-analytics/dashboard/)): filters for year, month, city, category and customer; KPI cards with year-over-year change; 5 charts and 2 top-10 tables.
- **Power BI** (`powerbi/SalesDashboard.pbip`): 3 pages (Sales Overview, Customers & Regions, Products & Discounts) with synced slicers for city, category, year, month and customer, built on a star-schema model with 14 DAX measures.

![Power BI: Sales Overview](images/powerbi_overview.png)
![Power BI: Customers & Regions](images/powerbi_customers.png)
![Power BI: Products & Discounts](images/powerbi_products.png)
- **Excel**: KPI dashboard built with `SUMIFS` and distinct counts via `FREQUENCY` array formulas, with Region / Category / Year dropdowns and charts.

## Data source
Tableau "Sample – Superstore" (sheets Orders, Returns, People), a public sample dataset of a US retailer selling office supplies, furniture and technology, downloaded from a public GitHub mirror by `src/download_data.py`.
