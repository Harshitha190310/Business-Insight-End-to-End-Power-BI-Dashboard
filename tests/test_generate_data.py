import pandas as pd

from pipeline import generate_data
from pipeline.config import FISCAL_YEARS, SQL_TABLES, DataPaths


def test_all_source_files_exist(data_dir):
    paths = DataPaths(data_dir)
    assert paths.dimensions_xlsx.exists()
    assert paths.opex_xlsx.exists()
    for table in SQL_TABLES:
        assert paths.sql_csv(table).exists(), table


def test_generation_is_deterministic(tmp_path):
    a = generate_data.generate(tmp_path / "a", n_pairs=200, seed=7)
    b = generate_data.generate(tmp_path / "b", n_pairs=200, seed=7)
    assert a == b
    fa = pd.read_csv(DataPaths(tmp_path / "a").sql_csv("fact_sales_monthly"))
    fb = pd.read_csv(DataPaths(tmp_path / "b").sql_csv("fact_sales_monthly"))
    pd.testing.assert_frame_equal(fa, fb)


def test_fact_keys_reference_master_data(raw):
    sales = raw["fact_sales_monthly"]
    assert set(sales["customer_code"]) <= set(raw["dim_customer"]["customer_code"])
    assert set(sales["product_code"]) <= set(raw["dim_product"]["product_code"])


def test_fiscal_year_starts_in_september(raw):
    s = raw["fact_sales_monthly"]
    d = pd.to_datetime(s["date"])
    expected = d.dt.year + (d.dt.month >= 9).astype(int)
    assert (s["fiscal_year"] == expected).all()
    assert set(s["fiscal_year"]) == set(FISCAL_YEARS)


def test_quantities_are_valid(raw):
    assert (raw["fact_sales_monthly"]["sold_quantity"] >= 1).all()
    assert (raw["fact_forecast_monthly"]["forecast_quantity"] >= 0).all()


def test_one_row_per_fact_key(raw):
    keys = ["date", "customer_code", "product_code"]
    assert not raw["fact_sales_monthly"].duplicated(keys).any()
    assert not raw["fact_forecast_monthly"].duplicated(keys).any()


def test_raw_master_data_contains_quality_issues(raw):
    """The Excel files are intentionally messy so the ETL has something to clean."""
    cust = raw["dim_customer"]
    has_whitespace = (cust["customer"] != cust["customer"].str.strip()).any() or \
        cust["customer"].str.contains("  ").any()
    has_bad_market = (~cust["market"].isin(raw["dim_market"]["market"])).any()
    assert has_whitespace and has_bad_market
    assert raw["dim_product"]["product_code"].duplicated().any()


def test_north_america_region_is_not_read_as_missing(raw):
    assert "NA" in set(raw["dim_market"]["region"])
    assert raw["dim_market"].notna().all().all()
