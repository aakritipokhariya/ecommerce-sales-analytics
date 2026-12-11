"""Step 2: clean the raw workbook and split it into analysis tables.

Input : data/raw/Sample - Superstore.xlsx  (sheets Orders, Returns, People)
Output: data/processed/
          customers.csv, products.csv, orders.csv, order_items.csv,
          returns.csv, regional_managers.csv   -> loaded into MySQL / Power BI
          sales_master.csv                     -> one flat row per order line (Excel, dashboard)
          cleaning_report.md                   -> what was found and fixed
"""
import pandas as pd

from src.config import PROCESSED_DIR, RAW_FILE


def snake(col: str) -> str:
    return col.strip().lower().replace(" ", "_").replace("-", "_")


def load_raw() -> dict[str, pd.DataFrame]:
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"{RAW_FILE} not found. Run: python -m src.download_data")
    sheets = pd.read_excel(RAW_FILE, sheet_name=["Orders", "Returns", "People"])
    return {name: df.rename(columns=snake) for name, df in sheets.items()}


def clean(raw: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], list[str]]:
    log: list[str] = []
    o = raw["Orders"].copy()
    log.append(f"Raw orders sheet: {len(o):,} rows, {o['order_id'].nunique():,} orders.")

    # 1. trim text columns
    text_cols = o.select_dtypes(include=["object", "string"]).columns
    o[text_cols] = o[text_cols].apply(lambda s: s.str.strip())

    # 2. exact duplicate lines (same everything except the row_id)
    dup = o.drop(columns="row_id").duplicated()
    log.append(f"Removed {dup.sum()} exact duplicate order line(s).")
    o = o[~dup]

    # 3. ZIP codes were stored as numbers, so New England ZIPs lost their leading zero (05401 -> 5401)
    short_zip = (o["postal_code"].astype(str).str.len() < 5).sum()
    o["postal_code"] = o["postal_code"].astype("Int64").astype(str).str.zfill(5)
    log.append(f"Restored the leading zero on {short_zip} ZIP code(s).")

    # 4. some product_ids carry more than one product_name -> keep the most frequent name
    names = o.groupby("product_id")["product_name"].agg(lambda s: s.value_counts().index[0])
    conflicts = (o.groupby("product_id")["product_name"].nunique() > 1).sum()
    o["product_name"] = o["product_id"].map(names)
    log.append(f"Standardised names for {conflicts} product_id(s) that had more than one name.")

    # 5. the same city name exists in several states (e.g. Springfield) -> build an unambiguous label
    multi_state = (o.groupby("city")["state"].nunique() > 1).sum()
    o["city_state"] = o["city"] + ", " + o["state"]
    log.append(f"{multi_state} city names appear in more than one state; added a 'city_state' column for filtering.")

    # 6. validity checks (should all be zero; the pipeline stops if not)
    checks = {
        "ship_date before order_date": (o["ship_date"] < o["order_date"]).sum(),
        "quantity <= 0": (o["quantity"] <= 0).sum(),
        "sales <= 0": (o["sales"] <= 0).sum(),
        "discount outside 0-1": (~o["discount"].between(0, 1)).sum(),
        "missing values": o.isna().sum().sum(),
    }
    for name, n in checks.items():
        log.append(f"Check '{name}': {n} row(s).")
    assert sum(checks.values()) == 0, f"Data checks failed: {checks}"

    # 7. order-level fields must be the same on every line of an order
    order_cols = ["order_date", "ship_date", "ship_mode", "customer_id", "city_state"]
    inconsistent = (o.groupby("order_id")[order_cols].nunique() > 1).any(axis=1).sum()
    log.append(f"Orders whose header fields differ between lines: {inconsistent}.")
    assert inconsistent == 0

    # 8. derived columns
    o["cost"] = (o["sales"] - o["profit"]).round(4)
    o["days_to_ship"] = (o["ship_date"] - o["order_date"]).dt.days

    # returns: one row per returned order
    r = raw["Returns"].copy()
    r = r[r["returned"].str.strip().str.lower() == "yes"].drop_duplicates("order_id")
    unknown = (~r["order_id"].isin(o["order_id"])).sum()
    log.append(f"Returns: {len(r)} returned orders ({unknown} not found in orders).")
    r = r[r["order_id"].isin(o["order_id"])][["order_id"]]

    people = raw["People"].rename(columns={"person": "regional_manager"})

    # ---------------- split into tables (star schema)
    customers = (o[["customer_id", "customer_name", "segment"]]
                 .drop_duplicates("customer_id").sort_values("customer_id"))
    products = (o[["product_id", "product_name", "category", "sub_category"]]
                .drop_duplicates("product_id").sort_values("product_id"))
    orders = (o[["order_id", "order_date", "ship_date", "ship_mode", "customer_id", "country",
                 "city", "state", "postal_code", "region", "city_state", "days_to_ship"]]
              .drop_duplicates("order_id").sort_values(["order_date", "order_id"]))
    orders["is_returned"] = orders["order_id"].isin(r["order_id"]).astype(int)
    order_items = o[["row_id", "order_id", "product_id", "quantity", "sales", "discount", "profit", "cost"]]

    # ---------------- flat table for Excel and the web dashboard
    master = (order_items
              .merge(orders, on="order_id")
              .merge(customers, on="customer_id")
              .merge(products, on="product_id")
              .merge(people, on="region", how="left"))
    master["order_month"] = master["order_date"].dt.strftime("%Y-%m")
    master["year"] = master["order_date"].dt.year
    master["quarter"] = "Q" + master["order_date"].dt.quarter.astype(str)
    master = master.sort_values(["order_date", "order_id", "row_id"]).reset_index(drop=True)

    log.append(f"Clean result: {len(order_items):,} order lines, {len(orders):,} orders, "
               f"{len(customers):,} customers, {len(products):,} products.")
    tables = {"customers": customers, "products": products, "orders": orders,
              "order_items": order_items, "returns": r, "regional_managers": people,
              "sales_master": master}
    return tables, log


def save(tables: dict[str, pd.DataFrame], log: list[str]) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(PROCESSED_DIR / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    report = "# Data cleaning report\n\n" + "\n".join(f"- {line}" for line in log) + "\n"
    (PROCESSED_DIR / "cleaning_report.md").write_text(report, encoding="utf-8")


def run() -> dict[str, pd.DataFrame]:
    tables, log = clean(load_raw())
    save(tables, log)
    for line in log:
        print(f"[clean] {line}")
    return tables


if __name__ == "__main__":
    run()
