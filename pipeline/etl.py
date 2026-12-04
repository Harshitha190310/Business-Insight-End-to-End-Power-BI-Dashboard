"""Extract, clean, transform and load the Business Insight 360 data.

This module is the Python twin of the Power Query steps in ``powerbi/power_query``:
the same cleaning rules and the same P&L calculation chain, so the numbers produced
here can be used to check the Power BI report.

P&L chain (per sales row = customer x product x month)::

    Gross Sales            = sold_quantity * gross_price
    Pre-Invoice Deduction  = Gross Sales * pre_invoice_discount_pct
    Net Invoice Sales      = Gross Sales - Pre-Invoice Deduction
    Post-Invoice Deduction = Net Invoice Sales * (discounts_pct + other_deductions_pct)
    Net Sales              = Net Invoice Sales - Post-Invoice Deduction
    COGS                   = sold_quantity * manufacturing_cost + Net Sales * (freight_pct + other_cost_pct)
    Gross Margin           = Net Sales - COGS
    Operational Expense    = Net Sales * (ads_promotions_pct + other_operational_expense_pct)
    Net Profit             = Gross Margin - Operational Expense
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DEFAULT_DATA_DIR, SQL_TABLES, DataPaths

# ---------------------------------------------------------------- extract


def extract(paths: DataPaths) -> dict[str, pd.DataFrame]:
    """Read every source table from the Excel files and the SQL export."""
    # "NA" is a real value here (the North America region), not a missing value
    na = {"keep_default_na": False, "na_values": [""]}
    sheets = pd.read_excel(paths.dimensions_xlsx, sheet_name=None, **na)
    raw = {
        "dim_customer": sheets["dim_customer"],
        "dim_product": sheets["dim_product"],
        "dim_market": sheets["dim_market"],
        "operational_expenses": pd.read_excel(paths.opex_xlsx, sheet_name="operational_expenses", **na),
    }
    for table in SQL_TABLES:
        raw[table] = pd.read_csv(paths.sql_csv(table), **na)
    return raw


# ---------------------------------------------------------------- clean


def clean_text(s: pd.Series) -> pd.Series:
    """Trim and collapse repeated internal whitespace."""
    return s.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)


def clean_markets(dim_market: pd.DataFrame) -> pd.DataFrame:
    out = dim_market.copy()
    for col in ("market", "sub_zone", "region"):
        out[col] = clean_text(out[col])
    return out.drop_duplicates("market").reset_index(drop=True)


def clean_customers(dim_customer: pd.DataFrame, dim_market: pd.DataFrame) -> pd.DataFrame:
    out = dim_customer.copy()
    for col in ("customer", "platform", "channel"):
        out[col] = clean_text(out[col])
    # map market names case-insensitively onto the canonical market list
    canonical = dict(zip(dim_market["market"].str.lower(), dim_market["market"]))
    key = clean_text(out["market"]).str.lower()
    unknown = sorted(set(key) - set(canonical))
    if unknown:
        raise ValueError(f"customers reference unknown markets: {unknown}")
    out["market"] = key.map(canonical)
    return out.drop_duplicates("customer_code").reset_index(drop=True)


def clean_products(dim_product: pd.DataFrame) -> pd.DataFrame:
    out = dim_product.copy()
    for col in out.columns:
        if pd.api.types.is_string_dtype(out[col]):
            out[col] = clean_text(out[col])
    return out.drop_duplicates().drop_duplicates("product_code").reset_index(drop=True)


def clean(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    data = dict(raw)
    data["dim_market"] = clean_markets(raw["dim_market"])
    data["dim_customer"] = clean_customers(raw["dim_customer"], data["dim_market"])
    data["dim_product"] = clean_products(raw["dim_product"])
    data["operational_expenses"] = raw["operational_expenses"].assign(
        market=lambda d: clean_text(d["market"]))
    for fact in ("fact_sales_monthly", "fact_forecast_monthly"):
        data[fact] = raw[fact].drop_duplicates().assign(date=lambda d: pd.to_datetime(d["date"]))
    return data


# ---------------------------------------------------------------- transform


def _lookup(left: pd.DataFrame, right: pd.DataFrame, on: list[str], **kw) -> pd.DataFrame:
    """Left join that fails loudly if any row finds no match (a broken lookup = wrong P&L)."""
    merged = left.merge(right, on=on, how="left", validate="many_to_one", **kw)
    added = [c for c in right.columns if c not in on]
    missing = merged[added].isna().any(axis=1)
    if missing.any():
        raise ValueError(f"{missing.sum()} rows have no match in lookup on {on}")
    return merged


def build_fact_pl(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Sales fact enriched with every price/cost/deduction and the full P&L."""
    f = data["fact_sales_monthly"]
    f = _lookup(f, data["dim_customer"][["customer_code", "market"]], ["customer_code"])
    f = _lookup(f, data["gross_price"], ["product_code", "fiscal_year"])
    mfg = data["manufacturing_cost"].rename(columns={"cost_year": "fiscal_year"})
    f = _lookup(f, mfg, ["product_code", "fiscal_year"])
    f = _lookup(f, data["pre_invoice_deductions"], ["customer_code", "fiscal_year"])
    f = _lookup(f, data["post_invoice_deductions"], ["customer_code", "fiscal_year"])
    f = _lookup(f, data["freight_cost"], ["market", "fiscal_year"])
    f = _lookup(f, data["operational_expenses"], ["market", "fiscal_year"])

    q = f["sold_quantity"].to_numpy(dtype=float)
    gs = q * f["gross_price"].to_numpy()
    pre = gs * f["pre_invoice_discount_pct"].to_numpy()
    nis = gs - pre
    post = nis * (f["discounts_pct"].to_numpy() + f["other_deductions_pct"].to_numpy())
    ns = nis - post
    mfg_amt = q * f["manufacturing_cost"].to_numpy()
    freight_amt = ns * f["freight_pct"].to_numpy()
    other_amt = ns * f["other_cost_pct"].to_numpy()
    cogs = mfg_amt + freight_amt + other_amt
    gm = ns - cogs
    ads = ns * f["ads_promotions_pct"].to_numpy()
    other_opex = ns * f["other_operational_expense_pct"].to_numpy()
    opex = ads + other_opex

    out = f[["date", "fiscal_year", "customer_code", "product_code", "market", "sold_quantity"]].copy()
    out["gross_sales"] = gs
    out["pre_invoice_deduction"] = pre
    out["net_invoice_sales"] = nis
    out["post_invoice_deduction"] = post
    out["net_sales"] = ns
    out["manufacturing_cost_amt"] = mfg_amt
    out["freight_cost_amt"] = freight_amt
    out["other_cost_amt"] = other_amt
    out["cogs"] = cogs
    out["gross_margin"] = gm
    out["ads_promotions"] = ads
    out["other_operational_expense"] = other_opex
    out["operational_expense"] = opex
    out["net_profit"] = gm - opex
    return out


def build_fact_forecast(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Actuals vs forecast at customer x product x month grain with error columns."""
    keys = ["date", "fiscal_year", "customer_code", "product_code"]
    f = data["fact_forecast_monthly"].merge(data["fact_sales_monthly"], on=keys, how="outer")
    f["sold_quantity"] = f["sold_quantity"].fillna(0).astype(int)
    f["forecast_quantity"] = f["forecast_quantity"].fillna(0).astype(int)
    f["net_error"] = f["forecast_quantity"] - f["sold_quantity"]
    f["abs_error"] = f["net_error"].abs()
    return _lookup(f, data["dim_customer"][["customer_code", "market"]], ["customer_code"])


def build_dim_date(fact: pd.DataFrame) -> pd.DataFrame:
    dates = pd.date_range(fact["date"].min(), fact["date"].max(), freq="MS")
    d = pd.DataFrame({"date": dates})
    d["fiscal_year"] = d["date"].dt.year + (d["date"].dt.month >= 9)
    fm = (d["date"].dt.month - 9) % 12 + 1
    d["fiscal_month_no"] = fm
    d["fiscal_quarter"] = "Q" + ((fm - 1) // 3 + 1).astype(str)
    d["month_name"] = d["date"].dt.strftime("%b")
    return d


def run(data_dir: Path = DEFAULT_DATA_DIR, write: bool = True) -> dict[str, pd.DataFrame]:
    """Full ETL. Returns the cleaned model tables; optionally writes small outputs to data/processed."""
    paths = DataPaths(Path(data_dir)).ensure()
    data = clean(extract(paths))
    model = {
        "dim_customer": data["dim_customer"],
        "dim_product": data["dim_product"],
        "dim_market": data["dim_market"],
        "dim_date": build_dim_date(data["fact_sales_monthly"]),
        "fact_pl": build_fact_pl(data),
        "fact_forecast": build_fact_forecast(data),
        "operational_expenses": data["operational_expenses"],
    }
    if write:
        for name in ("dim_customer", "dim_product", "dim_market", "dim_date", "operational_expenses"):
            model[name].to_csv(paths.processed_dir / f"{name}.csv", index=False)
    return model


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the ETL and print a short summary.")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = ap.parse_args(argv)
    model = run(args.data_dir)
    for name, df in model.items():
        print(f"{name:<22}{len(df):>12,} rows")
    print(f"Net Sales total: {model['fact_pl']['net_sales'].sum():,.0f}")


if __name__ == "__main__":
    main()
