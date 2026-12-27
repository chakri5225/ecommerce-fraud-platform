-- Gives Terraform its own login. Run it after setup.sql and dbt_setup.sql.
-- Don't run this template. The snowflake-keys command turns it into
-- snowflake/keys/terraform_setup.sql with your own public key filled in.

USE ROLE ACCOUNTADMIN;

-- Terraform manages warehouses, roles and the spending limit, so it needs the top role.
-- That makes its key the most powerful one in this project.
CREATE USER IF NOT EXISTS TERRAFORM_USER
  TYPE = SERVICE DEFAULT_ROLE = ACCOUNTADMIN;
ALTER USER TERRAFORM_USER SET RSA_PUBLIC_KEY = '__PUBLIC_KEY__';
GRANT ROLE ACCOUNTADMIN TO USER TERRAFORM_USER;

SELECT 'Terraform is ready' AS RESULT;
