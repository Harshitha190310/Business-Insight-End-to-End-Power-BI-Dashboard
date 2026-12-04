"""Build a local SQLite copy of the source database and run the SQL views.

SQLite needs no server, so anyone can run the SQL layer (and the tests) without
installing MySQL. The same ``sql/*.sql`` files also run on MySQL 8.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd

from .config import DEFAULT_DATA_DIR, SQL_DIR, SQL_TABLES, DataPaths


def run_sql_file(con: sqlite3.Connection, path: Path) -> None:
    con.executescript(path.read_text(encoding="utf-8"))


def build(data_dir: Path = DEFAULT_DATA_DIR, model: dict | None = None) -> Path:
    """Create ``data/warehouse/bi360.sqlite`` from the cleaned dims and the SQL export."""
    paths = DataPaths(Path(data_dir)).ensure()
    if paths.warehouse.exists():
        paths.warehouse.unlink()

    con = sqlite3.connect(paths.warehouse)
    try:
        run_sql_file(con, SQL_DIR / "01_create_tables.sql")
        # cleaned master data (written by the ETL step)
        for name in ("dim_market", "dim_customer", "dim_product", "operational_expenses"):
            df = model[name] if model else pd.read_csv(paths.processed_dir / f"{name}.csv",
                                                        keep_default_na=False, na_values=[""])
            df.to_sql(name, con, if_exists="append", index=False)
        for table in SQL_TABLES:
            for chunk in pd.read_csv(paths.sql_csv(table), chunksize=250_000,
                                     keep_default_na=False, na_values=[""]):
                chunk.to_sql(table, con, if_exists="append", index=False)
        run_sql_file(con, SQL_DIR / "02_views.sql")
        con.commit()
    finally:
        con.close()
    return paths.warehouse


def query(data_dir: Path, sql: str) -> pd.DataFrame:
    con = sqlite3.connect(DataPaths(Path(data_dir)).warehouse)
    try:
        return pd.read_sql_query(sql, con)
    finally:
        con.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = ap.parse_args(argv)
    path = build(args.data_dir)
    print(f"SQLite warehouse built: {path.relative_to(Path.cwd()) if path.is_relative_to(Path.cwd()) else path.name}")
    print(query(args.data_dir, "SELECT fiscal_year, ROUND(SUM(net_sales)/1e6, 2) AS net_sales_mln "
                               "FROM vw_pl GROUP BY fiscal_year ORDER BY fiscal_year").to_string(index=False))


if __name__ == "__main__":
    main()
