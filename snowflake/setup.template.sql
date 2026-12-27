-- Prepares a new Snowflake account for Airbyte.
-- Don't run this template. The snowflake-keys command turns it into
-- snowflake/keys/setup.sql with your own public key filled in.

USE ROLE ACCOUNTADMIN;

-- A spending limit: warehouses stop after 20 credits in a month
CREATE RESOURCE MONITOR IF NOT EXISTS FRAUD_PROJECT_LIMIT
  WITH CREDIT_QUOTA = 20 FREQUENCY = MONTHLY START_TIMESTAMP = IMMEDIATELY
  TRIGGERS ON 75 PERCENT DO NOTIFY
           ON 100 PERCENT DO SUSPEND;

-- The compute that loads data: smallest size, sleeps after 60 idle seconds
CREATE WAREHOUSE IF NOT EXISTS LOADING_WH
  WAREHOUSE_TYPE = STANDARD WAREHOUSE_SIZE = XSMALL
  AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE;
ALTER WAREHOUSE LOADING_WH SET RESOURCE_MONITOR = FRAUD_PROJECT_LIMIT;

-- Where the raw copy of the shop lands
CREATE DATABASE IF NOT EXISTS FRAUD_RAW;

-- What Airbyte is allowed to do: use that warehouse and create schemas in that database
CREATE ROLE IF NOT EXISTS AIRBYTE_ROLE;
GRANT ROLE AIRBYTE_ROLE TO ROLE SYSADMIN;
GRANT USAGE, OPERATE ON WAREHOUSE LOADING_WH TO ROLE AIRBYTE_ROLE;
GRANT USAGE, CREATE SCHEMA ON DATABASE FRAUD_RAW TO ROLE AIRBYTE_ROLE;

-- Airbyte's login. A SERVICE user has no password and signs in with a key.
CREATE USER IF NOT EXISTS AIRBYTE_USER
  TYPE = SERVICE DEFAULT_ROLE = AIRBYTE_ROLE DEFAULT_WAREHOUSE = LOADING_WH;
ALTER USER AIRBYTE_USER SET RSA_PUBLIC_KEY = '__PUBLIC_KEY__';
GRANT ROLE AIRBYTE_ROLE TO USER AIRBYTE_USER;

-- Your Snowflake address. Paste it into the Host box in Airbyte.
SELECT LOWER(CURRENT_ORGANIZATION_NAME() || '-' || CURRENT_ACCOUNT_NAME()) || '.snowflakecomputing.com' AS AIRBYTE_HOST;
