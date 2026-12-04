"""Shared paths and constants for the Business Insight 360 pipeline."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = ROOT / "data"
SQL_DIR = ROOT / "sql"
IMAGES_DIR = ROOT  # README references the preview images from the repo root

SEED = 42
FISCAL_YEARS = [2019, 2020, 2021, 2022]
FY_START_MONTH = 9  # fiscal year runs September -> August; FY2022 = Sep-2021 .. Aug-2022


def fiscal_year(dates: pd.Series) -> pd.Series:
    """Fiscal year for each date (September starts the next fiscal year)."""
    return dates.dt.year + (dates.dt.month >= FY_START_MONTH).astype(int)


@dataclass(frozen=True)
class DataPaths:
    """All file locations derived from one data directory (so tests can use a temp dir)."""

    data_dir: Path

    @property
    def excel_dir(self) -> Path:
        return self.data_dir / "raw" / "excel"

    @property
    def sql_export_dir(self) -> Path:
        return self.data_dir / "raw" / "sql_export"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def warehouse(self) -> Path:
        return self.data_dir / "warehouse" / "bi360.sqlite"

    @property
    def dimensions_xlsx(self) -> Path:
        return self.excel_dir / "dimensions.xlsx"

    @property
    def opex_xlsx(self) -> Path:
        return self.excel_dir / "operational_expenses.xlsx"

    def sql_csv(self, table: str) -> Path:
        return self.sql_export_dir / f"{table}.csv"

    def ensure(self) -> "DataPaths":
        for d in (self.excel_dir, self.sql_export_dir, self.processed_dir, self.warehouse.parent):
            d.mkdir(parents=True, exist_ok=True)
        return self


# Tables that live in the SQL source system (exported as CSV, loaded into MySQL / SQLite)
SQL_TABLES = [
    "fact_sales_monthly",
    "fact_forecast_monthly",
    "gross_price",
    "manufacturing_cost",
    "pre_invoice_deductions",
    "post_invoice_deductions",
    "freight_cost",
]
