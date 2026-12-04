"""Run the full Business Insight 360 pipeline end to end.

    python run_pipeline.py                 # full dataset (~1.4M sales rows)
    python run_pipeline.py --pairs 2000    # small, fast run
    python run_pipeline.py --skip-generate # reuse existing raw data

Steps:
    1. Generate source data   -> data/raw/excel/*.xlsx, data/raw/sql_export/*.csv
    2. ETL (clean + P&L)      -> data/processed/*.csv
    3. KPI summaries          -> data/processed/kpi_*.csv
    4. SQL warehouse (SQLite) -> data/warehouse/bi360.sqlite
    5. Dashboard previews     -> homepage.png, finance.png, sales.png, marketing.png, supplychain.png
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from pipeline import etl, generate_data, previews, warehouse
from pipeline.config import DEFAULT_DATA_DIR, IMAGES_DIR, DataPaths
from pipeline.kpis import forecast_summary, pl_summary


def step(msg: str):
    print(f"\n==> {msg}", flush=True)
    return time.perf_counter()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--pairs", type=int, default=generate_data.DEFAULT_PAIRS)
    ap.add_argument("--skip-generate", action="store_true")
    ap.add_argument("--skip-warehouse", action="store_true")
    ap.add_argument("--skip-previews", action="store_true")
    ap.add_argument("--images-dir", type=Path, default=IMAGES_DIR)
    args = ap.parse_args(argv)
    paths = DataPaths(args.data_dir).ensure()

    if not args.skip_generate:
        t = step("1/5 Generating source data")
        for name, n in generate_data.generate(args.data_dir, args.pairs).items():
            print(f"    {name:<26}{n:>12,} rows")
        print(f"    done in {time.perf_counter() - t:.1f}s")

    t = step("2/5 ETL: extract, clean, build P&L and forecast facts")
    model = etl.run(args.data_dir)
    print(f"    fact_pl {len(model['fact_pl']):,} rows, fact_forecast {len(model['fact_forecast']):,} rows "
          f"({time.perf_counter() - t:.1f}s)")

    t = step("3/5 KPI summaries")
    pl, fc = model["fact_pl"], model["fact_forecast"]
    by_year = pl_summary(pl, by="fiscal_year").merge(
        forecast_summary(fc, by="fiscal_year")[["fiscal_year", "forecast_accuracy", "net_error", "abs_error_pct"]],
        on="fiscal_year")
    by_year.to_csv(paths.processed_dir / "kpi_by_fiscal_year.csv", index=False)
    pl_summary(pl, by=["fiscal_year", "market"]).to_csv(paths.processed_dir / "kpi_by_market.csv", index=False)
    forecast_summary(fc, by=["fiscal_year", "market"]).to_csv(paths.processed_dir / "kpi_forecast_by_market.csv", index=False)
    cols = ["fiscal_year", "net_sales", "gm_pct", "net_profit_pct", "forecast_accuracy"]
    print(by_year[cols].to_string(index=False, formatters={
        "net_sales": lambda v: f"{v / 1e6:,.1f}M", "gm_pct": "{:.1%}".format,
        "net_profit_pct": "{:.1%}".format, "forecast_accuracy": "{:.1%}".format}))

    if not args.skip_warehouse:
        t = step("4/5 Building SQLite warehouse and SQL views")
        warehouse.build(args.data_dir, model)
        print(f"    data/warehouse/bi360.sqlite ({time.perf_counter() - t:.1f}s)")

    if not args.skip_previews:
        t = step("5/5 Rendering dashboard previews")
        for p in previews.render_all(model, args.images_dir):
            print(f"    {p.name}")

    print("\nPipeline finished.")


if __name__ == "__main__":
    main()
