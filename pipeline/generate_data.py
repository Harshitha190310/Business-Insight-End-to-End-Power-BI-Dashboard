"""Generate the synthetic source data for Business Insight 360.

The data describes "NovaTech", a fictional computer-hardware manufacturer that sells
through retailers, distributors and its own stores in 27 markets.

Two source systems are simulated, mirroring a typical enterprise setup:

* **Excel** (``data/raw/excel``) - master data maintained by business teams:
  customers, products, markets and operational-expense budgets. These files contain
  realistic data-quality issues (stray whitespace, inconsistent casing, duplicate
  rows) that the ETL step has to clean.
* **SQL database export** (``data/raw/sql_export``) - transactional and finance
  tables: monthly sales (~1.4M rows), monthly forecasts (~1.4M rows), gross price,
  manufacturing cost, pre/post-invoice deductions and freight cost.

Usage::

    python -m pipeline.generate_data            # full dataset (~1.4M sales rows)
    python -m pipeline.generate_data --pairs 500  # tiny dataset for quick tests
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DEFAULT_DATA_DIR, FISCAL_YEARS, SEED, DataPaths

# market, sub_zone, region, demand weight, forecast bias (>1 = over-forecast -> excess inventory)
MARKETS = [
    ("India", "India", "APAC", 3.0, 1.10),
    ("Indonesia", "ROA", "APAC", 1.0, 0.95),
    ("Japan", "ROA", "APAC", 0.9, 1.00),
    ("Philippines", "ROA", "APAC", 0.9, 1.05),
    ("South Korea", "ROA", "APAC", 1.2, 0.92),
    ("Pakistan", "ROA", "APAC", 0.5, 1.08),
    ("Bangladesh", "ROA", "APAC", 0.4, 0.97),
    ("China", "ROA", "APAC", 0.8, 1.03),
    ("Australia", "ANZ", "APAC", 0.8, 1.02),
    ("New Zealand", "ANZ", "APAC", 0.4, 0.96),
    ("Germany", "NE", "EU", 0.9, 1.04),
    ("United Kingdom", "NE", "EU", 1.0, 0.94),
    ("Netherlands", "NE", "EU", 0.6, 1.06),
    ("Norway", "NE", "EU", 0.5, 1.01),
    ("Sweden", "NE", "EU", 0.5, 0.98),
    ("Poland", "NE", "EU", 0.6, 1.07),
    ("Austria", "NE", "EU", 0.4, 0.93),
    ("France", "SE", "EU", 1.0, 1.09),
    ("Italy", "SE", "EU", 0.8, 0.95),
    ("Spain", "SE", "EU", 0.8, 1.02),
    ("Portugal", "SE", "EU", 0.4, 0.99),
    ("USA", "NA", "NA", 2.6, 0.97),
    ("Canada", "NA", "NA", 1.1, 1.04),
    ("Brazil", "LATAM", "LATAM", 0.5, 1.12),
    ("Mexico", "LATAM", "LATAM", 0.4, 0.90),
    ("Chile", "LATAM", "LATAM", 0.2, 1.05),
    ("Colombia", "LATAM", "LATAM", 0.2, 0.94),
]

# division, segment, category, number of product lines, gross price range, base monthly qty
CATALOG = [
    ("P & A", "Peripherals", "Mouse", 8, (8, 25), 40),
    ("P & A", "Peripherals", "Keyboard", 8, (12, 45), 30),
    ("P & A", "Peripherals", "Graphic Card", 6, (150, 520), 6),
    ("P & A", "Accessories", "Batteries", 4, (3, 9), 60),
    ("P & A", "Accessories", "Headphones", 6, (15, 120), 20),
    ("PC", "Notebook", "Personal Laptop", 8, (450, 1100), 4),
    ("PC", "Notebook", "Business Laptop", 7, (600, 1500), 3),
    ("PC", "Notebook", "Gaming Laptop", 6, (900, 2200), 2),
    ("PC", "Desktop", "Personal Desktop", 5, (400, 900), 2),
    ("PC", "Desktop", "Business Desktop", 5, (500, 1200), 2),
    ("N & S", "Networking", "Wi-Fi Extender", 6, (20, 70), 15),
    ("N & S", "Storage", "USB Flash Drives", 6, (5, 25), 45),
    ("N & S", "Storage", "External Solid State Drives", 6, (60, 220), 10),
]

SERIES = ["Aero", "Blaze", "Core", "Drift", "Echo", "Flux", "Glide", "Halo", "Ion", "Jet"]
VARIANTS = ["Standard", "Plus", "Premium", "Pro", "Ultra"]

CUSTOMER_PREFIXES = [
    "Apex", "Blue Ridge", "Cobalt", "Delta", "Everest", "Falcon", "Granite", "Horizon",
    "Ionic", "Jade", "Keystone", "Lumen", "Metro", "Nimbus", "Orbit", "Pinnacle",
    "Quantum", "Radiant", "Summit", "Titan", "Unity", "Vertex", "Willow", "Zenith",
]
CUSTOMER_SUFFIXES = ["Electronics", "Digital", "Stores", "Mart", "Tech", "Retail", "Online", "Supplies"]

SEASONALITY = {9: 1.15, 10: 1.30, 11: 1.45, 12: 1.35, 1: 0.90, 2: 0.85,
               3: 0.90, 4: 0.90, 5: 0.95, 6: 0.95, 7: 0.95, 8: 1.00}
GROWTH = {2019: 1.0, 2020: 1.35, 2021: 2.1, 2022: 2.6}
CHANNEL_FACTOR = {"Retailer": 1.0, "Distributor": 1.8, "Direct": 0.6}

DEFAULT_PAIRS = 33_700  # active customer-product pairs -> ~1.41M monthly sales rows


def build_markets() -> pd.DataFrame:
    return pd.DataFrame(
        [(m, s, r) for m, s, r, _, _ in MARKETS], columns=["market", "sub_zone", "region"]
    )


def build_products(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    idx = 1
    for division, segment, category, n_lines, (lo, hi), base_qty in CATALOG:
        series = rng.choice(SERIES, size=n_lines, replace=False)
        for s in series:
            line_name = f"NT {category} {s} {rng.integers(1, 9)}"
            base_price = rng.uniform(lo, hi)
            n_var = rng.integers(2, 5)
            for v_i, variant in enumerate(VARIANTS[:n_var]):
                rows.append({
                    "product_code": f"P{idx:05d}",
                    "division": division,
                    "segment": segment,
                    "category": category,
                    "product": line_name,
                    "variant": variant,
                    "_base_price": round(base_price * (1 + 0.18 * v_i), 2),
                    "_base_qty": base_qty * (1 - 0.12 * v_i),
                })
                idx += 1
    return pd.DataFrame(rows)


def build_customers(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    code = 90_001_001
    for market, _, _, weight, _ in MARKETS:
        # every market has the company's own brick & mortar store and e-store
        for name, platform in (("NovaTech Exclusive", "Brick & Mortar"), ("NovaTech e-Store", "E-Commerce")):
            rows.append((code, name, platform, "Direct", market, weight))
            code += 1
        n_external = max(3, int(round(weight * 4)))
        for _ in range(n_external):
            name = f"{rng.choice(CUSTOMER_PREFIXES)} {rng.choice(CUSTOMER_SUFFIXES)}"
            platform = rng.choice(["Brick & Mortar", "E-Commerce"], p=[0.6, 0.4])
            channel = rng.choice(["Retailer", "Distributor"], p=[0.75, 0.25])
            rows.append((code, name, platform, channel, market, weight))
            code += 1
    return pd.DataFrame(rows, columns=["customer_code", "customer", "platform", "channel", "market", "_weight"])


def build_sales_and_forecast(rng, customers, products, n_pairs):
    months = pd.date_range("2018-09-01", "2022-08-01", freq="MS")
    n_c, n_p, n_m = len(customers), len(products), len(months)

    # choose active customer-product pairs, favouring big markets
    pair_w = np.repeat(customers["_weight"].to_numpy(), n_p)
    pair_w = pair_w / pair_w.sum()
    n_pairs = min(n_pairs, n_c * n_p)
    flat = rng.choice(n_c * n_p, size=n_pairs, replace=False, p=pair_w)
    ci, pi = flat // n_p, flat % n_p

    # each product has a launch month (30% launched during the period)
    launch = np.where(rng.random(n_p) < 0.3, rng.integers(1, 30, n_p), 0)
    active = rng.random((n_pairs, n_m)) < 0.97
    active &= np.arange(n_m)[None, :] >= launch[pi][:, None]
    pair_idx, month_idx = np.nonzero(active)

    c_idx, p_idx = ci[pair_idx], pi[pair_idx]
    m_dates = months[month_idx]
    fy = (m_dates.year + (m_dates.month >= 9)).to_numpy()

    affinity = rng.lognormal(0, 0.5, n_pairs)[pair_idx]
    seasonal = np.array([SEASONALITY[m] for m in range(1, 13)])[m_dates.month.to_numpy() - 1]
    growth = np.vectorize(GROWTH.get)(fy)
    channel = customers["channel"].map(CHANNEL_FACTOR).to_numpy()[c_idx]
    weight = np.sqrt(customers["_weight"].to_numpy()[c_idx])
    lam = products["_base_qty"].to_numpy()[p_idx] * weight * channel * seasonal * growth * affinity
    sold = np.maximum(1, rng.poisson(lam))

    bias_by_market = {m: b for m, _, _, _, b in MARKETS}
    bias = customers["market"].map(bias_by_market).to_numpy()[c_idx]
    forecast = np.maximum(0, np.round(sold * bias * rng.lognormal(0, 0.28, len(sold)))).astype(int)

    keys = pd.DataFrame({
        "date": m_dates.strftime("%Y-%m-%d"),
        "fiscal_year": fy,
        "product_code": products["product_code"].to_numpy()[p_idx],
        "customer_code": customers["customer_code"].to_numpy()[c_idx],
    })
    sales = keys.assign(sold_quantity=sold)
    fc = keys.assign(forecast_quantity=forecast)
    return sales, fc


def build_finance(rng, customers, products):
    fys = np.array(FISCAL_YEARS)
    n_years = len(fys)

    # gross price & manufacturing cost per product per fiscal year (with yearly inflation)
    p_codes = np.repeat(products["product_code"].to_numpy(), n_years)
    yr = np.tile(np.arange(n_years), len(products))
    base = np.repeat(products["_base_price"].to_numpy(), n_years)
    infl = np.repeat(rng.uniform(0.02, 0.07, len(products)), n_years)
    price = base * (1 + infl) ** yr
    gross_price = pd.DataFrame({"product_code": p_codes, "fiscal_year": fys[yr], "gross_price": price.round(4)})

    cost_ratio = np.repeat(rng.uniform(0.38, 0.50, len(products)), n_years)
    cost_infl = np.repeat(rng.uniform(0.03, 0.08, len(products)), n_years)
    mfg = base * cost_ratio * (1 + cost_infl) ** yr
    manufacturing_cost = pd.DataFrame({"product_code": p_codes, "cost_year": fys[yr],
                                       "manufacturing_cost": mfg.round(4)})

    # deductions per customer per fiscal year
    c_codes = np.repeat(customers["customer_code"].to_numpy(), n_years)
    c_fy = np.tile(fys, len(customers))
    is_direct = np.repeat((customers["channel"] == "Direct").to_numpy(), n_years)
    pre_pct = np.where(is_direct, rng.uniform(0.02, 0.08, len(c_codes)), rng.uniform(0.05, 0.30, len(c_codes)))
    pre = pd.DataFrame({"customer_code": c_codes, "fiscal_year": c_fy,
                        "pre_invoice_discount_pct": pre_pct.round(4)})
    post = pd.DataFrame({
        "customer_code": c_codes, "fiscal_year": c_fy,
        "discounts_pct": rng.uniform(0.08, 0.18, len(c_codes)).round(4),
        "other_deductions_pct": rng.uniform(0.01, 0.04, len(c_codes)).round(4),
    })

    # freight & operational expense per market per fiscal year
    m_names = np.repeat([m[0] for m in MARKETS], n_years)
    m_fy = np.tile(fys, len(MARKETS))
    freight = pd.DataFrame({
        "market": m_names, "fiscal_year": m_fy,
        "freight_pct": rng.uniform(0.015, 0.035, len(m_names)).round(4),
        "other_cost_pct": rng.uniform(0.002, 0.006, len(m_names)).round(4),
    })
    opex = pd.DataFrame({
        "market": m_names, "fiscal_year": m_fy,
        "ads_promotions_pct": rng.uniform(0.06, 0.13, len(m_names)).round(4),
        "other_operational_expense_pct": rng.uniform(0.05, 0.10, len(m_names)).round(4),
    })
    return gross_price, manufacturing_cost, pre, post, freight, opex


def add_data_quality_issues(rng, customers, products):
    """Inject the kind of mess found in hand-maintained Excel master data."""
    customers = customers.copy()
    n = len(customers)
    ws = rng.random(n) < 0.06
    customers.loc[ws, "customer"] = "  " + customers.loc[ws, "customer"] + " "
    dbl = rng.random(n) < 0.04
    customers.loc[dbl, "customer"] = customers.loc[dbl, "customer"].str.replace(" ", "  ", n=1)
    low = rng.random(n) < 0.05
    customers.loc[low, "market"] = customers.loc[low, "market"].str.lower()
    pad = rng.random(n) < 0.03
    customers.loc[pad, "market"] = customers.loc[pad, "market"] + " "

    dupes = products.sample(n=min(5, len(products)), random_state=int(rng.integers(1_000_000)))
    products = pd.concat([products, dupes], ignore_index=True)
    return customers, products


def generate(data_dir: Path = DEFAULT_DATA_DIR, n_pairs: int = DEFAULT_PAIRS, seed: int = SEED) -> dict:
    """Generate all source files into ``data_dir``. Returns row counts per table."""
    rng = np.random.default_rng(seed)
    paths = DataPaths(Path(data_dir)).ensure()

    markets = build_markets()
    products = build_products(rng)
    customers = build_customers(rng)
    sales, forecast = build_sales_and_forecast(rng, customers, products, n_pairs)
    gross_price, mfg, pre, post, freight, opex = build_finance(rng, customers, products)

    dirty_customers, dirty_products = add_data_quality_issues(
        rng, customers.drop(columns="_weight"), products.drop(columns=["_base_price", "_base_qty"])
    )

    with pd.ExcelWriter(paths.dimensions_xlsx, engine="openpyxl") as xw:
        dirty_customers.to_excel(xw, sheet_name="dim_customer", index=False)
        dirty_products.to_excel(xw, sheet_name="dim_product", index=False)
        markets.to_excel(xw, sheet_name="dim_market", index=False)
    with pd.ExcelWriter(paths.opex_xlsx, engine="openpyxl") as xw:
        opex.to_excel(xw, sheet_name="operational_expenses", index=False)

    sql_tables = {
        "fact_sales_monthly": sales,
        "fact_forecast_monthly": forecast,
        "gross_price": gross_price,
        "manufacturing_cost": mfg,
        "pre_invoice_deductions": pre,
        "post_invoice_deductions": post,
        "freight_cost": freight,
    }
    for name, df in sql_tables.items():
        df.to_csv(paths.sql_csv(name), index=False)

    counts = {name: len(df) for name, df in sql_tables.items()}
    counts.update(dim_customer=len(dirty_customers), dim_product=len(dirty_products),
                  dim_market=len(markets), operational_expenses=len(opex))
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--pairs", type=int, default=DEFAULT_PAIRS, help="active customer-product pairs")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args(argv)
    counts = generate(args.data_dir, args.pairs, args.seed)
    for name, n in counts.items():
        print(f"{name:<26}{n:>12,}")


if __name__ == "__main__":
    main()
