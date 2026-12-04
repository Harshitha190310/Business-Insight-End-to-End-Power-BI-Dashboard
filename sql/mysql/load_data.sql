-- Load the generated data into MySQL 8.
--
-- 1. Run the Python pipeline first (python run_pipeline.py) so the CSV files exist.
-- 2. Start the client with local infile enabled, from the project root folder:
--        mysql --local-infile=1 -u root -p
-- 3. In the client:
--        CREATE DATABASE bi360;  USE bi360;
--        SOURCE sql/01_create_tables.sql;
--        SOURCE sql/mysql/load_data.sql;
--        SOURCE sql/02_views.sql;
--
-- Paths below are relative to the folder the mysql client was started from
-- (the project root). If your server rejects relative paths, replace them with
-- absolute paths.

SET GLOBAL local_infile = 1;

LOAD DATA LOCAL INFILE 'data/processed/dim_market.csv' INTO TABLE dim_market
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/processed/dim_customer.csv' INTO TABLE dim_customer
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/processed/dim_product.csv' INTO TABLE dim_product
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/processed/operational_expenses.csv' INTO TABLE operational_expenses
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/sql_export/fact_sales_monthly.csv' INTO TABLE fact_sales_monthly
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/sql_export/fact_forecast_monthly.csv' INTO TABLE fact_forecast_monthly
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/sql_export/gross_price.csv' INTO TABLE gross_price
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/sql_export/manufacturing_cost.csv' INTO TABLE manufacturing_cost
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/sql_export/pre_invoice_deductions.csv' INTO TABLE pre_invoice_deductions
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/sql_export/post_invoice_deductions.csv' INTO TABLE post_invoice_deductions
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/sql_export/freight_cost.csv' INTO TABLE freight_cost
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;
