# Data Model

## Sources

| Source | File / table | Rows (full run) | Content |
|---|---|---|---|
| Excel | `data/raw/excel/dimensions.xlsx` → `dim_customer` | 160 | Customers with platform, channel and market. Contains stray spaces, double spaces and mis-cased market names to clean. |
| Excel | `data/raw/excel/dimensions.xlsx` → `dim_product` | ~245 | Division › segment › category › product › variant. Contains duplicate rows. |
| Excel | `data/raw/excel/dimensions.xlsx` → `dim_market` | 27 | Market › sub-zone › region (APAC, EU, NA, LATAM) |
| Excel | `data/raw/excel/operational_expenses.xlsx` | 108 | Ads & promotions % and other operational expense % per market and fiscal year |
| SQL | `fact_sales_monthly` | ~1.4M | Sold quantity per customer × product × month |
| SQL | `fact_forecast_monthly` | ~1.4M | Forecast quantity per customer × product × month |
| SQL | `gross_price` | per product × FY | List price |
| SQL | `manufacturing_cost` | per product × FY | Unit manufacturing cost |
| SQL | `pre_invoice_deductions` | per customer × FY | Discount % taken on the invoice |
| SQL | `post_invoice_deductions` | per customer × FY | Promotional discounts % and other deductions % after invoicing |
| SQL | `freight_cost` | per market × FY | Freight % and other cost % of net sales |

The SQL tables are exported as CSV in `data/raw/sql_export/`. Load them into MySQL with
`sql/mysql/load_data.sql`. `python run_pipeline.py` also builds a SQLite copy at
`data/warehouse/bi360.sqlite`.

## Star schema (Power BI model)

```mermaid
erDiagram
    dim_date     ||--o{ fact_pl       : "date"
    dim_customer ||--o{ fact_pl       : "customer_code"
    dim_product  ||--o{ fact_pl       : "product_code"
    dim_market   ||--o{ fact_pl       : "market"
    dim_date     ||--o{ fact_forecast : "date"
    dim_customer ||--o{ fact_forecast : "customer_code"
    dim_product  ||--o{ fact_forecast : "product_code"
    dim_market   ||--o{ fact_forecast : "market"

    fact_pl {
        date date
        int fiscal_year
        int customer_code
        string product_code
        string market
        int sold_quantity
        currency gross_sales
        currency net_sales
        currency cogs
        currency gross_margin
        currency operational_expense
        currency net_profit
    }
    fact_forecast {
        date date
        int customer_code
        string product_code
        string market
        int forecast_quantity
        int sold_quantity
        int net_error
        int abs_error
    }
    dim_customer {
        int customer_code PK
        string customer
        string platform
        string channel
        string market
    }
    dim_product {
        string product_code PK
        string division
        string segment
        string category
        string product
        string variant
    }
    dim_market {
        string market PK
        string sub_zone
        string region
    }
    dim_date {
        date date PK
        int fiscal_year
        string fy_label
        int fiscal_month_no
        string fiscal_quarter
        string month_name
    }
```

All relationships are **one-to-many, single direction** (dimension filters fact).
`dim_customer[market]` is kept as an attribute only; it is **not** related to `dim_market`,
so there is exactly one filter path from `dim_market` to each fact table.

The price, cost, deduction and expense lookup tables are merged into `fact_pl` in Power
Query and are **not loaded** into the model.

## P&L logic

```
Gross Sales             = sold_quantity × gross_price
− Pre-Invoice Deduction = Gross Sales × pre_invoice_discount_pct
= Net Invoice Sales
− Post-Invoice Deduction= Net Invoice Sales × (discounts_pct + other_deductions_pct)
= Net Sales
− COGS                  = sold_quantity × manufacturing_cost + Net Sales × (freight_pct + other_cost_pct)
= Gross Margin                                   GM %  = Gross Margin / Net Sales
− Operational Expense   = Net Sales × (ads_promotions_pct + other_operational_expense_pct)
= Net Profit                                     NP %  = Net Profit / Net Sales
```

## Forecast logic

Calculated per customer × product × month, then summed:

```
Net Error         = forecast_quantity − sold_quantity      (> 0 → Excess Inventory, < 0 → Out of Stock)
ABS Error         = |Net Error|
Net Error %       = Σ Net Error / Σ forecast_quantity
ABS Error %       = Σ ABS Error / Σ forecast_quantity
Forecast Accuracy = max(0, 1 − ABS Error %)
```

The same formulas are implemented three times and tested against each other:
Power Query + DAX (`powerbi/`), SQL views (`sql/02_views.sql`) and Python (`pipeline/etl.py`, `pipeline/kpis.py`).

## Fiscal calendar

The fiscal year runs **September → August**. September 2021 is the first month of FY2022.
