-- Business Insight 360 - source database schema
-- Portable SQL: runs on MySQL 8 and SQLite 3 (used by the automated tests).

CREATE TABLE dim_market (
    market      VARCHAR(50) PRIMARY KEY,
    sub_zone    VARCHAR(20) NOT NULL,
    region      VARCHAR(20) NOT NULL
);

CREATE TABLE dim_customer (
    customer_code  BIGINT PRIMARY KEY,
    customer       VARCHAR(100) NOT NULL,
    platform       VARCHAR(30)  NOT NULL,
    channel        VARCHAR(30)  NOT NULL,
    market         VARCHAR(50)  NOT NULL REFERENCES dim_market (market)
);

CREATE TABLE dim_product (
    product_code  VARCHAR(10) PRIMARY KEY,
    division      VARCHAR(20)  NOT NULL,
    segment       VARCHAR(30)  NOT NULL,
    category      VARCHAR(50)  NOT NULL,
    product       VARCHAR(100) NOT NULL,
    variant       VARCHAR(30)  NOT NULL
);

CREATE TABLE fact_sales_monthly (
    date           DATE        NOT NULL,
    fiscal_year    INT         NOT NULL,
    product_code   VARCHAR(10) NOT NULL,
    customer_code  BIGINT      NOT NULL,
    sold_quantity  INT         NOT NULL,
    PRIMARY KEY (date, product_code, customer_code)
);

CREATE TABLE fact_forecast_monthly (
    date               DATE        NOT NULL,
    fiscal_year        INT         NOT NULL,
    product_code       VARCHAR(10) NOT NULL,
    customer_code      BIGINT      NOT NULL,
    forecast_quantity  INT         NOT NULL,
    PRIMARY KEY (date, product_code, customer_code)
);

CREATE TABLE gross_price (
    product_code  VARCHAR(10)   NOT NULL,
    fiscal_year   INT           NOT NULL,
    gross_price   DECIMAL(15,4) NOT NULL,
    PRIMARY KEY (product_code, fiscal_year)
);

CREATE TABLE manufacturing_cost (
    product_code        VARCHAR(10)   NOT NULL,
    cost_year           INT           NOT NULL,
    manufacturing_cost  DECIMAL(15,4) NOT NULL,
    PRIMARY KEY (product_code, cost_year)
);

CREATE TABLE pre_invoice_deductions (
    customer_code             BIGINT       NOT NULL,
    fiscal_year               INT          NOT NULL,
    pre_invoice_discount_pct  DECIMAL(6,4) NOT NULL,
    PRIMARY KEY (customer_code, fiscal_year)
);

CREATE TABLE post_invoice_deductions (
    customer_code         BIGINT       NOT NULL,
    fiscal_year           INT          NOT NULL,
    discounts_pct         DECIMAL(6,4) NOT NULL,
    other_deductions_pct  DECIMAL(6,4) NOT NULL,
    PRIMARY KEY (customer_code, fiscal_year)
);

CREATE TABLE freight_cost (
    market          VARCHAR(50)  NOT NULL,
    fiscal_year     INT          NOT NULL,
    freight_pct     DECIMAL(6,4) NOT NULL,
    other_cost_pct  DECIMAL(6,4) NOT NULL,
    PRIMARY KEY (market, fiscal_year)
);

CREATE TABLE operational_expenses (
    market                         VARCHAR(50)  NOT NULL,
    fiscal_year                    INT          NOT NULL,
    ads_promotions_pct             DECIMAL(6,4) NOT NULL,
    other_operational_expense_pct  DECIMAL(6,4) NOT NULL,
    PRIMARY KEY (market, fiscal_year)
);

CREATE INDEX ix_sales_customer ON fact_sales_monthly (customer_code, fiscal_year);
CREATE INDEX ix_sales_product  ON fact_sales_monthly (product_code, fiscal_year);
