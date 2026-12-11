"""Writes notebooks/sales_analysis.ipynb (the pipeline then executes it so outputs are saved)."""
import nbformat as nbf

from src.config import ROOT

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s))
code = lambda s: cells.append(nbf.v4.new_code_cell(s))

md("""# E-Commerce Customer & Sales Analytics
**Dataset:** Tableau *Sample – Superstore* (public dataset): 9,994 order lines, 5,009 orders, 793 customers, 2014–2017, United States.
**Tools:** Python (Pandas, Matplotlib) · SQL (MySQL) · Excel · Power BI
**Questions:** How are sales and profit trending? Which cities, categories and customers drive results? What hurts profit? How often are orders returned?

The cleaning is done in `src/clean.py` (report: `data/processed/cleaning_report.md`). KPI definitions live in `src/kpis.py`, shared with the tests and dashboards.""")

code("""import sys, pathlib
ROOT = pathlib.Path.cwd().parent if pathlib.Path.cwd().name == 'notebooks' else pathlib.Path.cwd()
sys.path.insert(0, str(ROOT))

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from src.kpis import load_master, kpis, kpis_by

pd.set_option('display.float_format', '{:,.2f}'.format)
plt.rcParams.update({'figure.figsize': (10, 4), 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.alpha': .3})
IMG = ROOT / 'images'
IMG.mkdir(exist_ok=True)
usd = mtick.FuncFormatter(lambda x, _: f'${x/1000:,.0f}K')

df = load_master()
print(f'{len(df):,} order lines | {df.order_date.min():%d %b %Y} to {df.order_date.max():%d %b %Y}')""")

md("## 1. Data cleaning summary")
code("""print((ROOT / 'data/processed/cleaning_report.md').read_text())""")

md("## 2. Headline KPIs")
code("""overall = kpis(df)
overall.to_frame('value')""")

code("""yearly = kpis_by(df, 'year')[['revenue', 'profit', 'profit_margin', 'orders', 'customers', 'avg_order_value', 'return_rate']]
yearly['revenue_growth_%'] = yearly['revenue'].pct_change() * 100
yearly""")

md("## 3. Sales trends")
code("""monthly = df.groupby('order_month')[['sales', 'profit']].sum()
ax = monthly.plot(marker='o', ms=3, title='Monthly revenue and profit')
ax.yaxis.set_major_formatter(usd); ax.set_xlabel('')
plt.tight_layout(); plt.savefig(IMG / 'monthly_trend.png', dpi=120); plt.show()""")

code("""season = df.groupby(df.order_date.dt.month)['sales'].sum()
season = season / season.sum() * 100
ax = season.plot.bar(title='Share of revenue by calendar month (2014-2017)', color='#4472C4')
ax.set_xticklabels(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], rotation=0)
ax.yaxis.set_major_formatter(mtick.PercentFormatter()); ax.set_xlabel('')
plt.tight_layout(); plt.show()
print(f"Sep + Nov + Dec = {season[[9, 11, 12]].sum():.1f}% of revenue")""")

md("## 4. Categories and the discount problem")
code("""sub = df.groupby(['category', 'sub_category']).agg(revenue=('sales', 'sum'), profit=('profit', 'sum'),
                                                 avg_discount=('discount', 'mean'))
sub['margin_%'] = sub['profit'] / sub['revenue'] * 100
sub = sub.sort_values('profit')
colors = ['#C00000' if p < 0 else '#4472C4' for p in sub['profit']]
ax = sub['profit'].droplevel(0).plot.barh(color=colors, figsize=(8, 6), title='Profit by sub-category')
ax.xaxis.set_major_formatter(usd); ax.set_ylabel('')
plt.tight_layout(); plt.savefig(IMG / 'profit_by_subcategory.png', dpi=120); plt.show()
sub""")

code("""bands = pd.cut(df['discount'], [-0.01, 0, 0.2, 0.4, 1], labels=['None', '1-20%', '21-40%', 'Over 40%'])
disc = df.groupby(bands, observed=True).agg(lines=('sales', 'size'), revenue=('sales', 'sum'), profit=('profit', 'sum'))
disc['margin_%'] = disc['profit'] / disc['revenue'] * 100
ax = disc['margin_%'].plot.bar(color=['#4472C4', '#4472C4', '#C00000', '#C00000'], title='Profit margin by discount level')
ax.yaxis.set_major_formatter(mtick.PercentFormatter()); ax.set_xlabel('Discount'); plt.xticks(rotation=0)
plt.tight_layout(); plt.savefig(IMG / 'margin_by_discount.png', dpi=120); plt.show()
disc""")

md("## 5. Cities and regions")
code("""city = df.groupby('city_state').agg(revenue=('sales', 'sum'), profit=('profit', 'sum'),
                                   orders=('order_id', 'nunique'), avg_discount=('discount', 'mean'))
print('Top 10 cities by revenue'); display(city.nlargest(10, 'revenue'))
print('Cities losing the most money'); display(city.nsmallest(5, 'profit'))""")

code("""region = kpis_by(df, 'region')[['revenue', 'profit_margin', 'orders', 'return_rate']]
region['return_rate'] *= 100
region.sort_values('revenue', ascending=False)""")

md("## 6. Customers")
code("""cust = df.groupby(['customer_id', 'customer_name', 'segment']).agg(
    orders=('order_id', 'nunique'), revenue=('sales', 'sum'), profit=('profit', 'sum')).reset_index()
top25 = cust.nlargest(len(cust) // 4, 'revenue')['revenue'].sum() / cust['revenue'].sum() * 100
print(f'Repeat customers (2+ orders): {(cust.orders > 1).mean():.1%}')
print(f'Top 25% of customers bring in {top25:.1f}% of revenue')
print(f'Customers with negative lifetime profit: {(cust.profit < 0).sum()} of {len(cust)}')
cust.nlargest(10, 'revenue')""")

code("""first = df.groupby('customer_id')['order_date'].min().dt.year.value_counts().sort_index()
first.rename('new_customers').to_frame()""")

code("""seg = kpis_by(df, 'segment')[['revenue', 'customers', 'profit_margin']]
seg['revenue_per_customer'] = seg['revenue'] / seg['customers']
seg""")

md("## 7. Returns")
code("""ret = df.drop_duplicates('order_id')
print('Return rate by region (%):'); display((ret.groupby('region')['is_returned'].mean() * 100).sort_values(ascending=False))
print('Return rate by ship mode (%):'); display((ret.groupby('ship_mode')['is_returned'].mean() * 100).sort_values(ascending=False))""")

md("""## 8. Key insights and recommendations
1. **Growing business.** Revenue grew 51% from 2014 to 2017 ($484K to $733K) and profit grew 89%.
2. **Strong year-end season.** September, November and December bring in 43% of yearly revenue. Plan stock and campaigns from August.
3. **Deep discounts destroy profit.** Lines with discounts of 21–40% run at a –15% margin, and lines above 40% at –77%. Cap discounts at 20% unless a promotion is planned to lose money on purpose.
4. **Tables and Bookcases lose money** (–$17.7K and –$3.5K) because of high average discounts (26% and 21%). Furniture as a whole makes only a 2.5% margin.
5. **Some big cities lose money:** Philadelphia, Houston, Chicago and San Antonio have negative profit with 33–38% average discounts.
6. **The West has a return problem:** 11.7% of West orders are returned, against about 3% in the other regions. Investigate the West's products, carriers and order handling.
7. **Customers are loyal:** 98% ordered more than once, and the top 25% of customers bring in 55% of revenue. 155 of 793 customers have negative lifetime profit, including the biggest spender.""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}


def build() -> None:
    out = ROOT / "notebooks" / "sales_analysis.ipynb"
    out.parent.mkdir(exist_ok=True)
    nbf.write(nb, out)
    print(f"[notebook] wrote {out.name}")


if __name__ == "__main__":
    build()
