# What the SQL scripts from steps 2 and 3 already made. The import blocks tell Terraform to
# take these over as they are. prevent_destroy makes Terraform stop with an error if a plan
# would ever delete or recreate one.
#
# Airbyte makes the tables in FRAUD_RAW and dbt makes the ones in FRAUD_ANALYTICS, so those
# are left out on purpose.

locals {
  # One warehouse, role and login for each tool
  tools = {
    airbyte = { warehouse = "LOADING_WH", database = "FRAUD_RAW", role = "AIRBYTE_ROLE", user = "AIRBYTE_USER" }
    dbt     = { warehouse = "TRANSFORM_WH", database = "FRAUD_ANALYTICS", role = "DBT_ROLE", user = "DBT_USER" }
  }
}

# The spending limit: warehouses stop after 20 credits in a month
import {
  to = snowflake_resource_monitor.project
  id = "\"FRAUD_PROJECT_LIMIT\""
}

resource "snowflake_resource_monitor" "project" {
  name            = "FRAUD_PROJECT_LIMIT"
  credit_quota    = 20
  notify_triggers = [75]
  suspend_trigger = 100

  lifecycle {
    prevent_destroy = true
    ignore_changes  = [frequency, start_timestamp]
  }
}

import {
  for_each = local.tools
  to       = snowflake_warehouse.tool[each.key]
  id       = "\"${each.value.warehouse}\""
}

resource "snowflake_warehouse" "tool" {
  for_each         = local.tools
  name             = each.value.warehouse
  warehouse_type   = "STANDARD"
  warehouse_size   = "XSMALL"
  auto_suspend     = 60
  auto_resume      = "true"
  resource_monitor = snowflake_resource_monitor.project.name

  lifecycle {
    prevent_destroy = true
    # Snowflake chose these when the warehouse was made. Leave them alone.
    ignore_changes = [
      enable_query_acceleration, generation, max_cluster_count, min_cluster_count,
      query_acceleration_max_scale_factor, resource_constraint, scaling_policy,
    ]
  }
}

import {
  for_each = local.tools
  to       = snowflake_database.tool[each.key]
  id       = "\"${each.value.database}\""
}

resource "snowflake_database" "tool" {
  for_each = local.tools
  name     = each.value.database

  lifecycle {
    prevent_destroy = true
  }
}

import {
  for_each = local.tools
  to       = snowflake_account_role.tool[each.key]
  id       = "\"${each.value.role}\""
}

resource "snowflake_account_role" "tool" {
  for_each = local.tools
  name     = each.value.role

  lifecycle {
    prevent_destroy = true
  }
}

import {
  for_each = local.tools
  to       = snowflake_service_user.tool[each.key]
  id       = "\"${each.value.user}\""
}

resource "snowflake_service_user" "tool" {
  for_each          = local.tools
  name              = each.value.user
  default_role      = snowflake_account_role.tool[each.key].name
  default_warehouse = snowflake_warehouse.tool[each.key].name

  lifecycle {
    prevent_destroy = true
    # snowflake/make_keys.sh looks after the keys. Snowflake chose the rest.
    ignore_changes = [rsa_public_key, default_secondary_roles_option, disabled, display_name, login_name]
  }
}
