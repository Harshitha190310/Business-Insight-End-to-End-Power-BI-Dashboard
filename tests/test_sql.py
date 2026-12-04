"""The SQL views must produce the same numbers as the Python ETL."""
import sqlite3

import pytest

from pipeline.config import SQL_DIR
from pipeline.kpis import forecast_summary, pl_summary
from pipeline.warehouse import query


def test_warehouse_row_counts(data_dir, warehouse_db, model):
    n = query(data_dir, "SELECT COUNT(*) AS n FROM vw_pl").n[0]
    assert n == len(model["fact_pl"])


@pytest.mark.parametrize("col", ["gross_sales", "net_invoice_sales", "net_sales", "cogs",
                                 "gross_margin", "operational_expense", "net_profit"])
def test_sql_pl_matches_python(data_dir, warehouse_db, model, col):
    sql = query(data_dir, f"SELECT fiscal_year, SUM({col}) AS v FROM vw_pl GROUP BY fiscal_year ORDER BY fiscal_year")
    py = pl_summary(model["fact_pl"], by="fiscal_year").sort_values("fiscal_year")
    assert sql["v"].tolist() == pytest.approx(py[col].tolist(), rel=1e-6)


def test_sql_forecast_matches_python(data_dir, warehouse_db, model):
    sql = query(data_dir, "SELECT SUM(abs_error) AS a, SUM(forecast_quantity) AS f, SUM(net_error) AS n "
                          "FROM vw_forecast_accuracy").iloc[0]
    py = forecast_summary(model["fact_forecast"]).iloc[0]
    assert sql.a == py.abs_error
    assert sql.f == py.forecast_quantity
    assert sql.n == py.net_error


def test_analysis_queries_run(warehouse_db):
    con = sqlite3.connect(warehouse_db)
    try:
        text = (SQL_DIR / "03_analysis_queries.sql").read_text(encoding="utf-8")
        statements = [s for s in text.split(";") if "SELECT" in s]  # leading comments are fine
        assert len(statements) == 5
        for stmt in statements:
            assert con.execute(stmt).fetchall(), stmt.strip()[:80]
    finally:
        con.close()
