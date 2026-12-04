import numpy as np
import pandas as pd
import pytest

from pipeline.kpis import forecast_summary, growth, pl_summary


def test_pl_summary_percentages(model):
    s = pl_summary(model["fact_pl"]).iloc[0]
    assert s.gm_pct == pytest.approx(s.gross_margin / s.net_sales)
    assert s.net_profit_pct == pytest.approx(s.net_profit / s.net_sales)
    assert 0 < s.gm_pct < 1


def test_pl_summary_grouped_totals_add_up(model):
    total = pl_summary(model["fact_pl"]).iloc[0]
    by_year = pl_summary(model["fact_pl"], by="fiscal_year")
    assert by_year["net_sales"].sum() == pytest.approx(total.net_sales)


def test_forecast_summary_small_example():
    fc = pd.DataFrame({
        "forecast_quantity": [100, 50],
        "sold_quantity": [80, 70],
        "net_error": [20, -20],
        "abs_error": [20, 20],
    })
    s = forecast_summary(fc).iloc[0]
    # errors cancel in net error but not in absolute error
    assert s.net_error == 0
    assert s.abs_error_pct == pytest.approx(40 / 150)
    assert s.forecast_accuracy == pytest.approx(1 - 40 / 150)
    assert s.risk == "Out of Stock"  # net error <= 0


def test_forecast_accuracy_is_clipped_at_zero():
    fc = pd.DataFrame({"forecast_quantity": [10], "sold_quantity": [100], "net_error": [-90], "abs_error": [90]})
    assert forecast_summary(fc).iloc[0].forecast_accuracy == 0


def test_forecast_accuracy_in_range(model):
    fa = forecast_summary(model["fact_forecast"], by="market")["forecast_accuracy"]
    assert fa.between(0, 1).all()


def test_growth():
    assert growth(110, 100) == pytest.approx(0.10)
    assert np.isnan(growth(5, 0))
