# New in step 5: a warehouse and a read-only role for the Power BI dashboard

resource "snowflake_warehouse" "report" {
  name                = "REPORT_WH"
  warehouse_type      = "STANDARD"
  warehouse_size      = "XSMALL"
  auto_suspend        = 60
  auto_resume         = "true"
  initially_suspended = true
  resource_monitor    = snowflake_resource_monitor.project.name
}

resource "snowflake_account_role" "report" {
  name    = "REPORT_ROLE"
  comment = "Reads the finished tables in FRAUD_ANALYTICS.MARTS and nothing else"
}

# SYSADMIN includes this role, so your own Snowflake login can use it
resource "snowflake_grant_account_role" "report_to_sysadmin" {
  role_name        = snowflake_account_role.report.name
  parent_role_name = "SYSADMIN"
}

resource "snowflake_grant_privileges_to_account_role" "report_warehouse" {
  account_role_name = snowflake_account_role.report.name
  privileges        = ["USAGE"]

  on_account_object {
    object_type = "WAREHOUSE"
    object_name = snowflake_warehouse.report.name
  }
}
