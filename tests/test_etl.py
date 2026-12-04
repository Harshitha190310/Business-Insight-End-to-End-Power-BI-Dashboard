import numpy as np
import pandas as pd
import pytest

from pipeline import etl


def test_clean_text():
    s = pd.Series(["  Apex  Electronics ", "Metro Mart"])
    assert etl.clean_text(s).tolist() == ["Apex Electronics", "Metro Mart"]


def test_customers_are_cleaned(model):
    cust = model["dim_customer"]
    assert (cust["customer"] == cust["customer"].str.strip()).all()
    assert not cust["customer"].str.contains("  ").any()
    assert cust["market"].isin(model["dim_market"]["market"]).all()
    assert cust["customer_code"].is_unique


def test_unknown_market_raises():
    markets = pd.DataFrame({"market": ["India"], "sub_zone": ["India"], "region": ["APAC"]})
    cust = pd.DataFrame({"customer_code": [1], "customer": ["X"], "platform": ["E-Commerce"],
                         "channel": ["Retailer"], "market": ["Atlantis"]})
    with pytest.raises(ValueError, match="unknown markets"):
        etl.clean_customers(cust, markets)


def test_products_are_deduplicated(model):
    assert model["dim_product"]["product_code"].is_unique


def test_fact_pl_keeps_every_sales_row(raw, model):
    assert len(model["fact_pl"]) == len(raw["fact_sales_monthly"])
    assert model["fact_pl"]["net_sales"].notna().all()


def test_pl_identities(model):
    f = model["fact_pl"]
    np.testing.assert_allclose(f["net_invoice_sales"], f["gross_sales"] - f["pre_invoice_deduction"])
    np.testing.assert_allclose(f["net_sales"], f["net_invoice_sales"] - f["post_invoice_deduction"])
    np.testing.assert_allclose(f["cogs"], f["manufacturing_cost_amt"] + f["freight_cost_amt"] + f["other_cost_amt"])
    np.testing.assert_allclose(f["gross_margin"], f["net_sales"] - f["cogs"])
    np.testing.assert_allclose(f["net_profit"], f["gross_margin"] - f["operational_expense"])
    assert (f["net_sales"] <= f["gross_sales"]).all()
    assert (f["net_sales"] > 0).all()


def test_pl_row_matches_hand_calculation(raw, model):
    """Recompute one row by hand from the raw lookup tables."""
    row = model["fact_pl"].iloc[0]
    fy, p, c, m = row.fiscal_year, row.product_code, row.customer_code, row.market
    pick = lambda df, **kv: df.loc[np.logical_and.reduce([df[k] == v for k, v in kv.items()])].iloc[0]
    gp = pick(raw["gross_price"], product_code=p, fiscal_year=fy).gross_price
    pre = pick(raw["pre_invoice_deductions"], customer_code=c, fiscal_year=fy).pre_invoice_discount_pct
    post = pick(raw["post_invoice_deductions"], customer_code=c, fiscal_year=fy)
    gs = row.sold_quantity * gp
    nis = gs * (1 - pre)
    ns = nis * (1 - post.discounts_pct - post.other_deductions_pct)
    assert row.gross_sales == pytest.approx(gs)
    assert row.net_sales == pytest.approx(ns)


def test_missing_lookup_fails_loudly():
    left = pd.DataFrame({"k": [1, 2]})
    right = pd.DataFrame({"k": [1], "v": [10.0]})
    with pytest.raises(ValueError, match="no match"):
        etl._lookup(left, right, ["k"])


def test_forecast_errors(model):
    f = model["fact_forecast"]
    assert (f["net_error"] == f["forecast_quantity"] - f["sold_quantity"]).all()
    assert (f["abs_error"] == f["net_error"].abs()).all()


def test_dim_date_fiscal_columns(model):
    d = model["dim_date"]
    sep = d[d["date"] == "2021-09-01"].iloc[0]
    aug = d[d["date"] == "2022-08-01"].iloc[0]
    assert (sep.fiscal_year, sep.fiscal_month_no, sep.fiscal_quarter) == (2022, 1, "Q1")
    assert (aug.fiscal_year, aug.fiscal_month_no, aug.fiscal_quarter) == (2022, 12, "Q4")
