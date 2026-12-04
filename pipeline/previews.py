"""Render the dashboard preview images used in the README.

The images are rendered with matplotlib from the same KPI functions that mirror the
DAX measures, laid out like the five Power BI report pages. Once the .pbix has been
built (see docs/BUILD_POWERBI_REPORT.md) they can be replaced with screenshots.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import IMAGES_DIR  # noqa: E402
from .kpis import forecast_summary, growth, pl_summary  # noqa: E402

# palette (validated reference palette, light mode)
SURFACE = "#ffffff"
PAGE_BG = "#f5f6f8"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
S1, S2 = "#257de0", "#f47230"  # categorical slots 1-2 (CY, LY)
GOOD, CRITICAL, WARNING = "#0aac23", "#dc3c3d", "#f2a600"
GOOD_TEXT, CRITICAL_TEXT = "#006c10", "#b42324"

PAGES = ["Home", "Finance", "Sales", "Marketing", "Supply Chain"]
FISCAL_MONTHS = ["Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT_2,
    "axes.titlecolor": TEXT,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 10,
})


# ---------------------------------------------------------------- formatting helpers

def money_tick(v: float) -> str:
    """Compact axis tick label: $0, $200M, $1.5B."""
    a = abs(v)
    if a >= 1e9:
        return f"${v / 1e9:g}B"
    if a >= 1e6:
        return f"${v / 1e6:g}M"
    if a >= 1e3:
        return f"${v / 1e3:g}K"
    return f"${v:g}"


def money(v: float) -> str:
    a = abs(v)
    if a >= 1e9:
        return f"${v / 1e9:,.2f}B"
    if a >= 1e6:
        return f"${v / 1e6:,.1f}M"
    if a >= 1e3:
        return f"${v / 1e3:,.0f}K"
    return f"${v:,.0f}"


def pct(v: float, digits: int = 1) -> str:
    return f"{v * 100:.{digits}f}%"


def qty(v: float) -> str:
    return f"{v / 1e6:,.2f}M" if abs(v) >= 1e6 else f"{v / 1e3:,.0f}K" if abs(v) >= 1e3 else f"{v:,.0f}"


# ---------------------------------------------------------------- layout helpers

def new_page(page: str, cy: int):
    fig = plt.figure(figsize=(16, 9), dpi=110, facecolor=PAGE_BG)
    fig.text(0.025, 0.955, "Business Insight 360", fontsize=20, fontweight="bold", color=TEXT, va="center")
    fig.text(0.025, 0.915, f"{page} view", fontsize=12, color=TEXT_2, va="center")
    # navigation tabs
    for i, p in enumerate(PAGES):
        active = p == page
        fig.text(0.47 + i * 0.105, 0.945, p, fontsize=11, va="center", ha="center",
                 color=TEXT if active else TEXT_2, fontweight="bold" if active else "normal",
                 bbox=dict(boxstyle="round,pad=0.45", fc=SURFACE if active else PAGE_BG,
                           ec=S1 if active else GRID, lw=1.2))
    # filter chips
    fig.text(0.975, 0.905, f"Fiscal Year: FY{cy}  ·  vs: FY{cy - 1}  ·  Region: All  ·  Customer: All",
             fontsize=9.5, color=TEXT_2, ha="right", va="center")
    fig.text(0.025, 0.018, "Preview rendered with Python from the project dataset (fictional company: NovaTech). "
             "Numbers match the DAX measures in powerbi/dax/measures.dax.", fontsize=8.5, color=TEXT_2)
    return fig


def card(fig, rect):
    ax = fig.add_axes(rect)
    ax.set_facecolor(SURFACE)
    for s in ax.spines.values():
        s.set_visible(False)
    return ax


def chart_axes(fig, rect, title, label_space=0.045):
    """A white card with a title and a plot area; label_space = figure width reserved for y labels."""
    bg = card(fig, rect)
    bg.set_xticks([]); bg.set_yticks([])
    l, b, w, h = rect
    ax = fig.add_axes([l + label_space + 0.012, b + 0.12 * h, w - label_space - 0.045, h * 0.70])
    ax.set_facecolor(SURFACE)
    fig.text(l + 0.012, b + h - 0.03, title, fontsize=11.5, fontweight="bold", color=TEXT, va="center")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    return ax


def kpi_tile(fig, rect, label, value, change=None, change_fmt="pct", good_when_up=True, note=""):
    ax = card(fig, rect)
    ax.set_xticks([]); ax.set_yticks([])
    ax.text(0.06, 0.80, label, fontsize=10.5, color=TEXT_2, transform=ax.transAxes, va="center")
    ax.text(0.06, 0.48, value, fontsize=22, fontweight="bold", color=TEXT, transform=ax.transAxes, va="center")
    if change is not None and np.isfinite(change) and round(abs(change) * 100, 1) == 0:
        ax.text(0.06, 0.17, "● no change vs LY", fontsize=10, color=TEXT_2,
                transform=ax.transAxes, va="center", fontweight="bold")
    elif change is not None and np.isfinite(change):
        up = change >= 0
        good = up == good_when_up
        arrow = "▲" if up else "▼"
        txt = f"{arrow} {pct(abs(change)) if change_fmt == 'pct' else f'{abs(change) * 100:.1f} pts'} vs LY"
        ax.text(0.06, 0.17, txt, fontsize=10, color=GOOD_TEXT if good else CRITICAL_TEXT,
                transform=ax.transAxes, va="center", fontweight="bold")
    if note:
        ax.text(0.94, 0.17, note, fontsize=9, color=TEXT_2, transform=ax.transAxes, va="center", ha="right")


def table(fig, rect, title, header, rows, col_align=None, highlight=None):
    ax = card(fig, rect)
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    l, b, w, h = rect
    fig.text(l + 0.012, b + h - 0.03, title, fontsize=11.5, fontweight="bold", color=TEXT, va="center")
    n = len(rows) + 1
    top, bottom = 0.84, 0.04
    step = (top - bottom) / n
    xs = np.linspace(0.04, 0.96, len(header) + 1)[:-1]
    col_align = col_align or ["left"] + ["right"] * (len(header) - 1)
    widths = 0.92 / len(header)
    for j, hd in enumerate(header):
        x = xs[j] if col_align[j] == "left" else xs[j] + widths
        ax.text(x, top - step / 2, hd, fontsize=9.5, fontweight="bold", color=TEXT_2,
                ha=col_align[j], va="center")
    ax.plot([0.03, 0.97], [top - step, top - step], color=GRID, lw=1)
    for i, row in enumerate(rows):
        y = top - step * (i + 1.5)
        bold = highlight is not None and i in highlight
        for j, cell in enumerate(row):
            x = xs[j] if col_align[j] == "left" else xs[j] + widths
            color = TEXT
            if isinstance(cell, tuple):
                cell, color = cell
            ax.text(x, y, cell, fontsize=9.5, color=color, ha=col_align[j], va="center",
                    fontweight="bold" if bold else "normal")


def money_axis(ax, axis="y"):
    fmt = matplotlib.ticker.FuncFormatter(lambda v, _: money_tick(v))
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def pct_axis(ax, axis="y"):
    a = ax.yaxis if axis == "y" else ax.xaxis
    lo, hi = a.get_view_interval()
    digits = 0 if abs(hi - lo) >= 0.05 else 1
    a.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v * 100:.{digits}f}%"))


def hbar(ax, labels, values, color=S1, fmt=money, colors=None):
    y = np.arange(len(labels))[::-1]
    ax.barh(y, values, color=colors if colors is not None else color, height=0.62, edgecolor=SURFACE, lw=2)
    ax.set_yticks(y, labels)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, lw=0.8)
    span = max(abs(np.nanmax(values)), abs(np.nanmin(values)), 1e-9)
    for yi, v in zip(y, values):
        ax.text(v + span * 0.01 * (1 if v >= 0 else -1), yi, fmt(v), va="center",
                ha="left" if v >= 0 else "right", fontsize=9, color=TEXT)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5))
    lo = min(0, np.nanmin(values)) * 1.6
    ax.set_xlim(lo, max(0, np.nanmax(values)) * 1.18 + (span * 0.05 if lo < 0 else 0))
    ax.tick_params(axis="y", labelsize=9.5, labelcolor=TEXT)


def cy_ly_lines(ax, cy_vals, ly_vals, cy, fmt_axis, fmt_val):
    x = np.arange(12)
    ax.plot(x, ly_vals, color=S2, lw=2, marker="o", ms=4.5)
    ax.plot(x, cy_vals, color=S1, lw=2, marker="o", ms=4.5)
    ax.set_xticks(x, FISCAL_MONTHS)
    fmt_axis(ax)
    # direct labels at the line ends
    ax.text(11.25, cy_vals[-1], f"FY{cy}", color=TEXT, fontsize=9, va="center", fontweight="bold")
    ax.text(11.25, ly_vals[-1], f"FY{cy - 1}", color=TEXT, fontsize=9, va="center")
    ax.set_xlim(-0.4, 12.2)
    ax.legend(handles=[plt.Line2D([], [], color=S1, lw=2), plt.Line2D([], [], color=S2, lw=2)],
              labels=[f"FY{cy}", f"FY{cy - 1}"], loc="lower right", bbox_to_anchor=(1.0, 1.0),
              frameon=False, fontsize=9, ncols=2, borderaxespad=0.2)


def monthly(df, cy, col_fn):
    """Return 12 fiscal-month values for a fiscal year using col_fn(groupby-frame)."""
    d = df[df["fiscal_year"] == cy]
    fm = ((d["date"].dt.month - 9) % 12)
    out = col_fn(d.groupby(fm))
    return out.reindex(range(12)).to_numpy()


# ---------------------------------------------------------------- pages

def page_home(m, cy, out):
    pl, fc = m["pl"], m["fc"]
    s_cy, s_ly = pl_summary(pl[pl.fiscal_year == cy]).iloc[0], pl_summary(pl[pl.fiscal_year == cy - 1]).iloc[0]
    f_cy, f_ly = forecast_summary(fc[fc.fiscal_year == cy]).iloc[0], forecast_summary(fc[fc.fiscal_year == cy - 1]).iloc[0]
    fig = new_page("Home", cy)
    tiles = [
        ("Net Sales", money(s_cy.net_sales), growth(s_cy.net_sales, s_ly.net_sales), "pct", True),
        ("Gross Margin %", pct(s_cy.gm_pct), s_cy.gm_pct - s_ly.gm_pct, "pts", True),
        ("Net Profit %", pct(s_cy.net_profit_pct), s_cy.net_profit_pct - s_ly.net_profit_pct, "pts", True),
        ("Forecast Accuracy", pct(f_cy.forecast_accuracy), f_cy.forecast_accuracy - f_ly.forecast_accuracy, "pts", True),
    ]
    for i, (lab, val, chg, f, g) in enumerate(tiles):
        kpi_tile(fig, [0.025 + i * 0.2375, 0.72, 0.225, 0.145], lab, val, chg, f, g)

    ax = chart_axes(fig, [0.025, 0.06, 0.6, 0.63], "Net Sales by fiscal month")
    ns = lambda g: g["net_sales"].sum()
    cy_ly_lines(ax, monthly(pl, cy, ns), monthly(pl, cy - 1, ns), cy, money_axis, money)

    reg = pl[pl.fiscal_year == cy].merge(m["markets"], on="market").groupby("region")["net_sales"].sum().sort_values(ascending=False)
    ax = chart_axes(fig, [0.64, 0.06, 0.335, 0.63], f"Net Sales by region, FY{cy}", label_space=0.04)
    hbar(ax, reg.index.tolist(), reg.to_numpy())
    money_axis(ax, "x")
    fig.savefig(out / "homepage.png", facecolor=PAGE_BG)
    plt.close(fig)


def page_finance(m, cy, out):
    pl = m["pl"]
    s_cy, s_ly = pl_summary(pl[pl.fiscal_year == cy]).iloc[0], pl_summary(pl[pl.fiscal_year == cy - 1]).iloc[0]
    fig = new_page("Finance", cy)
    tiles = [
        ("Gross Sales", money(s_cy.gross_sales), growth(s_cy.gross_sales, s_ly.gross_sales)),
        ("Net Invoice Sales", money(s_cy.net_invoice_sales), growth(s_cy.net_invoice_sales, s_ly.net_invoice_sales)),
        ("Net Sales", money(s_cy.net_sales), growth(s_cy.net_sales, s_ly.net_sales)),
        ("Gross Margin", money(s_cy.gross_margin), growth(s_cy.gross_margin, s_ly.gross_margin)),
    ]
    for i, (lab, val, chg) in enumerate(tiles):
        kpi_tile(fig, [0.025 + i * 0.2375, 0.72, 0.225, 0.145], lab, val, chg)

    lines = [("Gross Sales", "gross_sales"), ("Pre-Invoice Deduction", "pre_invoice_deduction"),
             ("Net Invoice Sales", "net_invoice_sales"), ("Post-Invoice Deduction", "post_invoice_deduction"),
             ("Net Sales", "net_sales"), ("COGS", "cogs"), ("Gross Margin", "gross_margin")]
    rows = []
    for label, col in lines:
        c, l = s_cy[col], s_ly[col]
        g = growth(c, l)
        rows.append([label, money(c), money(l), (f"{'▲' if g >= 0 else '▼'} {pct(abs(g))}", TEXT)])
    g = s_cy.gm_pct - s_ly.gm_pct
    rows.append(["GM %", pct(s_cy.gm_pct), pct(s_ly.gm_pct),
                 (f"{'▲' if g >= 0 else '▼'} {abs(g) * 100:.1f} pts", GOOD_TEXT if g >= 0 else CRITICAL_TEXT)])
    table(fig, [0.025, 0.06, 0.37, 0.63], f"P&L statement, FY{cy} vs FY{cy - 1}",
          ["Line item", f"FY{cy}", f"FY{cy - 1}", "Change"], rows, highlight={4, 6, 7})

    ax = chart_axes(fig, [0.41, 0.385, 0.565, 0.305], "Gross Margin % by fiscal month")
    gm = lambda g: g["gross_margin"].sum() / g["net_sales"].sum()
    cy_ly_lines(ax, monthly(pl, cy, gm), monthly(pl, cy - 1, gm), cy, pct_axis, pct)

    div = (pl[pl.fiscal_year == cy].merge(m["products"][["product_code", "division"]], on="product_code")
           .groupby("division")["net_sales"].sum().sort_values(ascending=False))
    ax = chart_axes(fig, [0.41, 0.06, 0.565, 0.305], f"Net Sales by division, FY{cy}", label_space=0.04)
    hbar(ax, div.index.tolist(), div.to_numpy())
    money_axis(ax, "x")
    fig.savefig(out / "finance.png", facecolor=PAGE_BG)
    plt.close(fig)


def page_sales(m, cy, out):
    pl = m["pl"][m["pl"].fiscal_year == cy]
    pl_ly = m["pl"][m["pl"].fiscal_year == cy - 1]
    fig = new_page("Sales", cy)
    s, s_ly = pl_summary(pl).iloc[0], pl_summary(pl_ly).iloc[0]
    units, units_ly = pl["sold_quantity"].sum(), pl_ly["sold_quantity"].sum()
    n_cust = pl["customer_code"].nunique()
    tiles = [
        ("Net Sales", money(s.net_sales), growth(s.net_sales, s_ly.net_sales), ""),
        ("Units Sold", qty(units), growth(units, units_ly), ""),
        ("Gross Margin %", pct(s.gm_pct), s.gm_pct - s_ly.gm_pct, ""),
        ("Active Customers", f"{n_cust:,}", None, f"{pl['market'].nunique()} markets"),
    ]
    for i, (lab, val, chg, note) in enumerate(tiles):
        kpi_tile(fig, [0.025 + i * 0.2375, 0.72, 0.225, 0.145], lab, val, chg,
                 "pts" if "%" in lab else "pct", note=note)

    cust = (pl.merge(m["customers"][["customer_code", "customer"]], on="customer_code")
            .pipe(pl_summary, by="customer").sort_values("net_sales", ascending=False).head(10))
    rows = [[r.customer, money(r.net_sales), money(r.gross_margin), pct(r.gm_pct)] for r in cust.itertuples()]
    table(fig, [0.025, 0.06, 0.465, 0.63], f"Top 10 customers by Net Sales, FY{cy}",
          ["Customer", "Net Sales", "Gross Margin", "GM %"], rows)

    prod = (pl.merge(m["products"][["product_code", "product", "variant"]], on="product_code")
            .assign(name=lambda d: d["product"] + " (" + d["variant"] + ")")
            .groupby("name")["net_sales"].sum().sort_values(ascending=False).head(10))
    ax = chart_axes(fig, [0.505, 0.06, 0.47, 0.63], f"Top 10 products by Net Sales, FY{cy}", label_space=0.17)
    hbar(ax, prod.index.tolist(), prod.to_numpy())
    money_axis(ax, "x")
    fig.savefig(out / "sales.png", facecolor=PAGE_BG)
    plt.close(fig)


def page_marketing(m, cy, out):
    pl = m["pl"][m["pl"].fiscal_year == cy]
    pl_ly = m["pl"][m["pl"].fiscal_year == cy - 1]
    s, s_ly = pl_summary(pl).iloc[0], pl_summary(pl_ly).iloc[0]
    ads, ads_ly = pl["ads_promotions"].sum(), pl_ly["ads_promotions"].sum()
    fig = new_page("Marketing", cy)
    tiles = [
        ("Operational Expense", money(s.operational_expense), growth(s.operational_expense, s_ly.operational_expense), "pct", False),
        ("Ads & Promotions", money(ads), growth(ads, ads_ly), "pct", False),
        ("Net Profit", money(s.net_profit), growth(s.net_profit, s_ly.net_profit), "pct", True),
        ("Net Profit %", pct(s.net_profit_pct), s.net_profit_pct - s_ly.net_profit_pct, "pts", True),
    ]
    for i, (lab, val, chg, f, g) in enumerate(tiles):
        kpi_tile(fig, [0.025 + i * 0.2375, 0.72, 0.225, 0.145], lab, val, chg, f, g)

    mk = pl_summary(pl, by="market").sort_values("net_profit_pct", ascending=False)
    ax = chart_axes(fig, [0.025, 0.06, 0.47, 0.63], f"Net Profit % by market, FY{cy}", label_space=0.07)
    vals = mk["net_profit_pct"].to_numpy()
    hbar(ax, mk["market"].tolist(), vals, colors=np.where(vals >= 0, S1, CRITICAL), fmt=pct)
    pct_axis(ax, "x")
    ax.tick_params(axis="y", labelsize=8.5)

    seg = (pl.merge(m["products"][["product_code", "segment"]], on="product_code")
           .pipe(pl_summary, by="segment").sort_values("net_profit", ascending=False))
    ax = chart_axes(fig, [0.51, 0.385, 0.465, 0.305], f"Net Profit by segment, FY{cy}", label_space=0.06)
    hbar(ax, seg["segment"].tolist(), seg["net_profit"].to_numpy())
    money_axis(ax, "x")

    ch = (pl.merge(m["customers"][["customer_code", "channel"]], on="customer_code")
          .pipe(pl_summary, by="channel").sort_values("net_sales", ascending=False))
    rows = [[r.channel, money(r.net_sales), money(r.operational_expense), pct(r.gm_pct), pct(r.net_profit_pct)]
            for r in ch.itertuples()]
    table(fig, [0.51, 0.06, 0.465, 0.305], f"Profitability by channel, FY{cy}",
          ["Channel", "Net Sales", "OpEx", "GM %", "NP %"], rows)
    fig.savefig(out / "marketing.png", facecolor=PAGE_BG)
    plt.close(fig)


def page_supply_chain(m, cy, out):
    fc = m["fc"]
    f, f_ly = forecast_summary(fc[fc.fiscal_year == cy]).iloc[0], forecast_summary(fc[fc.fiscal_year == cy - 1]).iloc[0]
    fig = new_page("Supply Chain", cy)
    tiles = [
        ("Forecast Accuracy", pct(f.forecast_accuracy), f.forecast_accuracy - f_ly.forecast_accuracy, "pts", True, ""),
        ("Net Error", qty(f.net_error), None, "pct", True, f.risk),
        ("Net Error %", pct(f.net_error_pct), None, "pts", True, ""),
        ("ABS Error %", pct(f.abs_error_pct), f.abs_error_pct - f_ly.abs_error_pct, "pts", False, ""),
    ]
    for i, (lab, val, chg, fm, g, note) in enumerate(tiles):
        kpi_tile(fig, [0.025 + i * 0.2375, 0.72, 0.225, 0.145], lab, val, chg, fm, g, note=note)

    ax = chart_axes(fig, [0.025, 0.385, 0.47, 0.305], "Forecast Accuracy by fiscal month")
    fa = lambda g: 1 - g["abs_error"].sum() / g["forecast_quantity"].sum()
    cy_ly_lines(ax, monthly(fc, cy, fa), monthly(fc, cy - 1, fa), cy, pct_axis, pct)

    mk = forecast_summary(fc[fc.fiscal_year == cy], by="market").sort_values("net_error_pct")
    ax = chart_axes(fig, [0.51, 0.06, 0.465, 0.63], f"Net Error % by market, FY{cy}", label_space=0.07)
    vals = mk["net_error_pct"].to_numpy()
    hbar(ax, mk["market"].tolist(), vals, colors=np.where(vals > 0, WARNING, CRITICAL), fmt=pct)
    pct_axis(ax, "x")
    ax.tick_params(axis="y", labelsize=8.5)
    ax.legend(handles=[matplotlib.patches.Patch(color=WARNING, label="▲ Excess Inventory (over-forecast)"),
                       matplotlib.patches.Patch(color=CRITICAL, label="▼ Out of Stock (under-forecast)")],
              loc="lower left", bbox_to_anchor=(0.0, 1.0), ncols=2, frameon=False, fontsize=9, borderaxespad=0.2)

    cust = (fc[fc.fiscal_year == cy].merge(m["customers"][["customer_code", "customer", "market"]],
                                            on=["customer_code", "market"])
            .assign(name=lambda d: d["customer"] + " · " + d["market"])
            .pipe(forecast_summary, by="name").sort_values("forecast_accuracy").head(6))
    rows = [[r.name, pct(r.forecast_accuracy), qty(r.net_error),
             ("▲ Excess" if r.risk == "Excess Inventory" else "▼ Out of Stock",
              "#8a5a00" if r.risk == "Excess Inventory" else CRITICAL_TEXT)] for r in cust.itertuples()]
    table(fig, [0.025, 0.06, 0.47, 0.305], f"Lowest forecast accuracy customers, FY{cy}",
          ["Customer · Market", "Accuracy", "Net Error", "Risk"], rows)
    fig.savefig(out / "supplychain.png", facecolor=PAGE_BG)
    plt.close(fig)


def render_all(model: dict[str, pd.DataFrame], out_dir: Path = IMAGES_DIR) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    m = {"pl": model["fact_pl"], "fc": model["fact_forecast"], "markets": model["dim_market"],
         "products": model["dim_product"], "customers": model["dim_customer"]}
    cy = int(model["fact_pl"]["fiscal_year"].max())
    for fn in (page_home, page_finance, page_sales, page_marketing, page_supply_chain):
        fn(m, cy, out_dir)
    return [out_dir / n for n in ("homepage.png", "finance.png", "sales.png", "marketing.png", "supplychain.png")]
