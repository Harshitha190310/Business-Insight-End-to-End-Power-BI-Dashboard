-- Business Insight 360 - P&L view chain
-- Each view adds one step of the P&L so every number can be traced back.
-- Portable SQL: runs on MySQL 8 and SQLite 3.

-- 1. Gross sales and pre-invoice discount
CREATE VIEW vw_sales_preinv AS
SELECT
    s.date,
    s.fiscal_year,
    s.customer_code,
    c.market,
    s.product_code,
    s.sold_quantity,
    g.gross_price,
    s.sold_quantity * g.gross_price                               AS gross_sales,
    s.sold_quantity * g.gross_price * pre.pre_invoice_discount_pct AS pre_invoice_deduction
FROM fact_sales_monthly s
JOIN dim_customer c            ON c.customer_code = s.customer_code
JOIN gross_price g             ON g.product_code = s.product_code AND g.fiscal_year = s.fiscal_year
JOIN pre_invoice_deductions pre ON pre.customer_code = s.customer_code AND pre.fiscal_year = s.fiscal_year;

-- 2. Net invoice sales and post-invoice deductions
CREATE VIEW vw_sales_postinv AS
SELECT
    v.*,
    v.gross_sales - v.pre_invoice_deduction AS net_invoice_sales,
    (v.gross_sales - v.pre_invoice_deduction)
        * (post.discounts_pct + post.other_deductions_pct) AS post_invoice_deduction
FROM vw_sales_preinv v
JOIN post_invoice_deductions post
  ON post.customer_code = v.customer_code AND post.fiscal_year = v.fiscal_year;

-- 3. Net sales
CREATE VIEW vw_net_sales AS
SELECT
    v.*,
    v.net_invoice_sales - v.post_invoice_deduction AS net_sales
FROM vw_sales_postinv v;

-- 4. Full P&L: COGS, gross margin, operational expense, net profit
CREATE VIEW vw_pl AS
SELECT
    n.*,
    n.sold_quantity * m.manufacturing_cost                               AS manufacturing_cost_amt,
    n.net_sales * f.freight_pct                                          AS freight_cost_amt,
    n.net_sales * f.other_cost_pct                                       AS other_cost_amt,
    n.sold_quantity * m.manufacturing_cost
        + n.net_sales * (f.freight_pct + f.other_cost_pct)              AS cogs,
    n.net_sales
        - (n.sold_quantity * m.manufacturing_cost
           + n.net_sales * (f.freight_pct + f.other_cost_pct))          AS gross_margin,
    n.net_sales * (o.ads_promotions_pct + o.other_operational_expense_pct) AS operational_expense,
    n.net_sales
        - (n.sold_quantity * m.manufacturing_cost
           + n.net_sales * (f.freight_pct + f.other_cost_pct))
        - n.net_sales * (o.ads_promotions_pct + o.other_operational_expense_pct) AS net_profit
FROM vw_net_sales n
JOIN manufacturing_cost m   ON m.product_code = n.product_code AND m.cost_year = n.fiscal_year
JOIN freight_cost f         ON f.market = n.market AND f.fiscal_year = n.fiscal_year
JOIN operational_expenses o ON o.market = n.market AND o.fiscal_year = n.fiscal_year;

-- 5. Forecast vs actuals at customer x product x month grain
--    (both facts have one row per key; a forecast with no sale counts as 0 sold)
CREATE VIEW vw_forecast_accuracy AS
SELECT
    fc.date,
    fc.fiscal_year,
    fc.customer_code,
    fc.product_code,
    fc.forecast_quantity,
    COALESCE(s.sold_quantity, 0)                            AS sold_quantity,
    fc.forecast_quantity - COALESCE(s.sold_quantity, 0)     AS net_error,
    ABS(fc.forecast_quantity - COALESCE(s.sold_quantity, 0)) AS abs_error
FROM fact_forecast_monthly fc
LEFT JOIN fact_sales_monthly s
  ON s.date = fc.date AND s.product_code = fc.product_code AND s.customer_code = fc.customer_code;
