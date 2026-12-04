# data/

This folder is filled by `python run_pipeline.py`. The generated files are not committed
(the two fact tables are ~1.4M rows each); the generator uses a fixed seed, so every run
produces exactly the same data.

```
data/
├── raw/
│   ├── excel/                  # source system 1: Excel master data (intentionally messy)
│   │   ├── dimensions.xlsx     #   sheets: dim_customer, dim_product, dim_market
│   │   └── operational_expenses.xlsx
│   └── sql_export/             # source system 2: SQL database tables as CSV
│       ├── fact_sales_monthly.csv
│       ├── fact_forecast_monthly.csv
│       ├── gross_price.csv
│       ├── manufacturing_cost.csv
│       ├── pre_invoice_deductions.csv
│       ├── post_invoice_deductions.csv
│       └── freight_cost.csv
├── processed/                  # cleaned dimensions + KPI summaries for checking the report
└── warehouse/
    └── bi360.sqlite            # SQLite database with all tables and the P&L views
```

All companies, customers and products are fictional.
