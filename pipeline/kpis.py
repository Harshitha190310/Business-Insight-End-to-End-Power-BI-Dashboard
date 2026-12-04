"""KPI calculations - the Python reference implementation of the DAX measures.

Every function here has a matching measure in ``powerbi/dax/measures.dax``; use the
outputs (``data/processed/kpi_*.csv``) to check that the Power BI report shows the
same numbers.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PL_COLUMNS = [
    "gross_sales", "pre_invoice_deduction", "net_invoice_sales", "post_invoice_deduction",
    "net_sales", "cogs", "gross_margin", "operational_expense", "net_profit",
]


def _safe_div(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(b == 0, np.nan, a / b)


def pl_summary(fact_pl: pd.DataFrame, by: str | list[str] | None = None) -> pd.DataFrame:
    """P&L totals plus GM % and Net Profit %, optionally grouped."""
    if by is None:
        totals = fact_pl[PL_COLUMNS].sum().to_frame().T
    else:
        totals = fact_pl.groupby(by, observed=True)[PL_COLUMNS].sum().reset_index()
    totals["gm_pct"] = _safe_div(totals["gross_margin"], totals["net_sales"])
    totals["net_profit_pct"] = _safe_div(totals["net_profit"], totals["net_sales"])
    return totals


def forecast_summary(fact_fc: pd.DataFrame, by: str | list[str] | None = None) -> pd.DataFrame:
    """Forecast KPIs. Errors are summed at customer x product x month grain first.

    * Net Error %       = Net Error / Forecast
    * ABS Error %       = ABS Error / Forecast
    * Forecast Accuracy = max(0, 1 - ABS Error %)
    * Risk              = "Excess Inventory" if Net Error > 0 else "Out of Stock"
    """
    cols = ["forecast_quantity", "sold_quantity", "net_error", "abs_error"]
    if by is None:
        t = fact_fc[cols].sum().to_frame().T
    else:
        t = fact_fc.groupby(by, observed=True)[cols].sum().reset_index()
    t["net_error_pct"] = _safe_div(t["net_error"], t["forecast_quantity"])
    t["abs_error_pct"] = _safe_div(t["abs_error"], t["forecast_quantity"])
    t["forecast_accuracy"] = np.clip(1 - t["abs_error_pct"], 0, None)
    t["risk"] = np.where(t["net_error"] > 0, "Excess Inventory", "Out of Stock")
    return t


def growth(current: float, previous: float) -> float:
    """Change vs last year (CY vs LY)."""
    return float("nan") if previous == 0 else current / previous - 1
