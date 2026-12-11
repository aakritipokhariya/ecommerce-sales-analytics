"""Data-quality and KPI tests. Run with:  pytest -q
They check the cleaned data and that every KPI reconciles across tables."""
import pandas as pd
import pytest

from src.config import PROCESSED_DIR
from src.kpis import kpis

TABLES = ["customers", "products", "orders", "order_items", "returns", "regional_managers", "sales_master"]


@pytest.fixture(scope="module")
def t():
    missing = [n for n in TABLES if not (PROCESSED_DIR / f"{n}.csv").exists()]
    if missing:
        pytest.skip(f"run `python run_pipeline.py` first (missing: {missing})")
    return {n: pd.read_csv(PROCESSED_DIR / f"{n}.csv", dtype={"postal_code": str}) for n in TABLES}


def test_primary_keys_unique(t):
    for name, key in [("customers", "customer_id"), ("products", "product_id"), ("orders", "order_id"),
                      ("order_items", "row_id"), ("returns", "order_id")]:
        assert t[name][key].is_unique, f"{name}.{key} has duplicates"


def test_foreign_keys_resolve(t):
    assert t["order_items"]["order_id"].isin(t["orders"]["order_id"]).all()
    assert t["order_items"]["product_id"].isin(t["products"]["product_id"]).all()
    assert t["orders"]["customer_id"].isin(t["customers"]["customer_id"]).all()
    assert t["returns"]["order_id"].isin(t["orders"]["order_id"]).all()


def test_no_missing_values(t):
    for name in TABLES:
        assert t[name].isna().sum().sum() == 0, f"{name} has missing values"


def test_postal_codes_are_five_digits(t):
    assert t["orders"]["postal_code"].str.fullmatch(r"\d{5}").all()


def test_no_exact_duplicate_lines(t):
    assert not t["order_items"].drop(columns="row_id").duplicated().any()


def test_values_in_valid_ranges(t):
    oi = t["order_items"]
    assert (oi["quantity"] > 0).all()
    assert (oi["sales"] > 0).all()
    assert oi["discount"].between(0, 1).all()
    assert ((oi["sales"] - oi["profit"] - oi["cost"]).abs() < 0.01).all()


def test_master_reconciles_with_tables(t):
    m, oi = t["sales_master"], t["order_items"]
    assert len(m) == len(oi)
    assert m["sales"].sum() == pytest.approx(oi["sales"].sum())
    assert m["profit"].sum() == pytest.approx(oi["profit"].sum())
    assert m["order_id"].nunique() == len(t["orders"])
    assert m["customer_id"].nunique() == len(t["customers"])


def test_return_flag_matches_returns_table(t):
    assert t["orders"]["is_returned"].sum() == len(t["returns"])


def test_kpi_values(t):
    k = kpis(t["sales_master"])
    assert k.orders == 5009
    assert k.customers == 793
    assert k.revenue == pytest.approx(2_296_919.49, abs=1)
    assert k.profit == pytest.approx(286_409.08, abs=1)
    assert k.return_rate == pytest.approx(296 / 5009)
