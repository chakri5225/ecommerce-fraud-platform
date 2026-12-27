# Who may do what. Snowflake accepts a grant that is already there, so adding these again
# changes nothing.

resource "snowflake_grant_account_role" "tool_to_user" {
  for_each  = local.tools
  role_name = snowflake_account_role.tool[each.key].name
  user_name = snowflake_service_user.tool[each.key].name
}

resource "snowflake_grant_account_role" "tool_to_sysadmin" {
  for_each         = local.tools
  role_name        = snowflake_account_role.tool[each.key].name
  parent_role_name = "SYSADMIN"
}

resource "snowflake_grant_privileges_to_account_role" "tool_warehouse" {
  for_each          = local.tools
  account_role_name = snowflake_account_role.tool[each.key].name
  privileges        = ["USAGE", "OPERATE"]

  on_account_object {
    object_type = "WAREHOUSE"
    object_name = snowflake_warehouse.tool[each.key].name
  }
}

# Each tool builds in its own database
resource "snowflake_grant_privileges_to_account_role" "tool_database" {
  for_each          = local.tools
  account_role_name = snowflake_account_role.tool[each.key].name
  privileges        = ["USAGE", "CREATE SCHEMA"]

  on_account_object {
    object_type = "DATABASE"
    object_name = snowflake_database.tool[each.key].name
  }
}

# Two roles read data that another tool makes: dbt reads the raw tables, and reports read
# the finished ones. Neither can change them.
locals {
  readers = {
    dbt    = { role = snowflake_account_role.tool["dbt"].name, database = snowflake_database.tool["airbyte"].name, schema = "SHOP" }
    report = { role = snowflake_account_role.report.name, database = snowflake_database.tool["dbt"].name, schema = "MARTS" }
  }
}

resource "snowflake_grant_privileges_to_account_role" "read_database" {
  for_each          = local.readers
  account_role_name = each.value.role
  privileges        = ["USAGE"]

  on_account_object {
    object_type = "DATABASE"
    object_name = each.value.database
  }
}

resource "snowflake_grant_privileges_to_account_role" "read_schema" {
  for_each          = local.readers
  account_role_name = each.value.role
  privileges        = ["USAGE"]

  on_schema {
    schema_name = "\"${each.value.database}\".\"${each.value.schema}\""
  }
}

resource "snowflake_grant_privileges_to_account_role" "read_tables" {
  for_each          = local.readers
  account_role_name = each.value.role
  privileges        = ["SELECT"]

  on_schema_object {
    all {
      object_type_plural = "TABLES"
      in_schema          = "\"${each.value.database}\".\"${each.value.schema}\""
    }
  }
}

# FUTURE covers tables that are made or rebuilt later
resource "snowflake_grant_privileges_to_account_role" "read_future_tables" {
  for_each          = local.readers
  account_role_name = each.value.role
  privileges        = ["SELECT"]

  on_schema_object {
    future {
      object_type_plural = "TABLES"
      in_schema          = "\"${each.value.database}\".\"${each.value.schema}\""
    }
  }
}
