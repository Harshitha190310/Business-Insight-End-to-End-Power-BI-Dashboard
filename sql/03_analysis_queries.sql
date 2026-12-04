-- Business Insight 360 - ad-hoc analysis queries (run after 01 and 02)
-- Portable SQL: runs on MySQL 8 and SQLite 3.

-- Net sales, gross margin % and net profit % by fiscal year
SELECT fiscal_year,
       ROUND(SUM(net_sales) / 1e6, 2)                       AS net_sales_mln,
       ROUND(100.0 * SUM(gross_margin) / SUM(net_sales), 2) AS gm_pct,
       ROUND(100.0 * SUM(net_profit) / SUM(net_sales), 2)   AS net_profit_pct
FROM vw_pl
GROUP BY fiscal_year
ORDER BY fiscal_year;

-- Top 10 customers by net sales in FY2022
SELECT c.customer, c.market,
       ROUND(SUM(p.net_sales) / 1e6, 2)                         AS net_sales_mln,
       ROUND(100.0 * SUM(p.gross_margin) / SUM(p.net_sales), 2) AS gm_pct
FROM vw_pl p
JOIN dim_customer c ON c.customer_code = p.customer_code
WHERE p.fiscal_year = 2022
GROUP BY c.customer_code, c.customer, c.market
ORDER BY SUM(p.net_sales) DESC
LIMIT 10;

-- Top 5 markets by net sales in FY2022 with region
SELECT p.market, m.region, ROUND(SUM(p.net_sales) / 1e6, 2) AS net_sales_mln
FROM vw_pl p
JOIN dim_market m ON m.market = p.market
WHERE p.fiscal_year = 2022
GROUP BY p.market, m.region
ORDER BY SUM(p.net_sales) DESC
LIMIT 5;

-- Product performance by division and segment in FY2022
SELECT d.division, d.segment,
       SUM(p.sold_quantity)                                     AS units,
       ROUND(SUM(p.net_sales) / 1e6, 2)                         AS net_sales_mln,
       ROUND(100.0 * SUM(p.gross_margin) / SUM(p.net_sales), 2) AS gm_pct
FROM vw_pl p
JOIN dim_product d ON d.product_code = p.product_code
WHERE p.fiscal_year = 2022
GROUP BY d.division, d.segment
ORDER BY net_sales_mln DESC;

-- Forecast accuracy and inventory risk by customer in FY2022
SELECT c.customer, c.market,
       SUM(f.net_error)                                                   AS net_error,
       ROUND(100.0 * SUM(f.abs_error) / SUM(f.forecast_quantity), 2)      AS abs_error_pct,
       ROUND(100.0 * (1 - 1.0 * SUM(f.abs_error) / SUM(f.forecast_quantity)), 2) AS forecast_accuracy_pct,
       CASE WHEN SUM(f.net_error) > 0 THEN 'Excess Inventory' ELSE 'Out of Stock' END AS risk
FROM vw_forecast_accuracy f
JOIN dim_customer c ON c.customer_code = f.customer_code
WHERE f.fiscal_year = 2022
GROUP BY c.customer_code, c.customer, c.market
ORDER BY forecast_accuracy_pct DESC;
