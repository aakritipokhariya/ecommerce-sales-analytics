"""KPI definitions, in one place so the notebook, tests and dashboards all agree.

Revenue      = SUM(sales)          (sales are already after discount)
Profit       = SUM(profit)
Margin       = Profit / Revenue
Orders       = COUNT DISTINCT order_id
Customers    = COUNT DISTINCT customer_id
AOV          = Revenue / Orders
Return rate  = returned orders / orders     (Superstore records returns per order)
"""
import pandas as pd

from src.config import PROCESSED_DIR


def load_master() -> pd.DataFrame:
    return pd.read_csv(PROCESSED_DIR / "sales_master.csv", parse_dates=["order_date", "ship_date"])


def kpis(df: pd.DataFrame) -> pd.Series:
    revenue = df["sales"].sum()
    profit = df["profit"].sum()
    orders = df["order_id"].nunique()
    returned_orders = df.loc[df["is_returned"] == 1, "order_id"].nunique()
    return pd.Series({
        "revenue": revenue,
        "profit": profit,
        "profit_margin": profit / revenue if revenue else 0.0,
        "orders": orders,
        "customers": df["customer_id"].nunique(),
        "units_sold": df["quantity"].sum(),
        "avg_order_value": revenue / orders if orders else 0.0,
        "returned_orders": returned_orders,
        "return_rate": returned_orders / orders if orders else 0.0,
        "returned_sales": df.loc[df["is_returned"] == 1, "sales"].sum(),
    })


def kpis_by(df: pd.DataFrame, by) -> pd.DataFrame:
    return df.groupby(by).apply(kpis, include_groups=False)


def print_summary(df: pd.DataFrame) -> None:
    k = kpis(df)
    print("[kpis] Revenue        ${:,.0f}".format(k.revenue))
    print("[kpis] Profit         ${:,.0f}  ({:.1%} margin)".format(k.profit, k.profit_margin))
    print("[kpis] Orders         {:,}".format(int(k.orders)))
    print("[kpis] Customers      {:,}".format(int(k.customers)))
    print("[kpis] Avg order      ${:,.2f}".format(k.avg_order_value))
    print("[kpis] Return rate    {:.2%}  ({} returned orders)".format(k.return_rate, int(k.returned_orders)))


if __name__ == "__main__":
    print_summary(load_master())
