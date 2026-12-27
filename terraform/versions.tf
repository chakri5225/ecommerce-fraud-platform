terraform {
  required_version = "~> 1.17"

  required_providers {
    snowflake = {
      source  = "snowflakedb/snowflake"
      version = "2.25.0"
    }
  }
}

variable "snowflake_account" {
  description = "Your Snowflake address, such as yourorg-youraccount. It comes from SNOWFLAKE_ACCOUNT in .env."
  type        = string

  validation {
    condition     = can(regex("^(https://)?[A-Za-z0-9]+-[A-Za-z0-9_-]+(\\.snowflakecomputing\\.com)?/?$", trimspace(var.snowflake_account)))
    error_message = "Set SNOWFLAKE_ACCOUNT in .env. It looks like yourorg-youraccount.snowflakecomputing.com."
  }
}

variable "private_key_file" {
  description = "The key TERRAFORM_USER signs in with."
  type        = string
  default     = "/keys/terraform_key.p8"
}

variable "report_public_key_file" {
  description = "The public half of the key Power BI signs in with. The snowflake-keys command makes it."
  type        = string
  default     = "/keys/report_key.pub"
}

locals {
  account      = trimsuffix(trimsuffix(trimprefix(trimspace(var.snowflake_account), "https://"), "/"), ".snowflakecomputing.com")
  organization = split("-", local.account)[0]
}

provider "snowflake" {
  organization_name = local.organization
  account_name      = trimprefix(local.account, "${local.organization}-")
  user              = "TERRAFORM_USER"
  role              = "ACCOUNTADMIN"
  authenticator     = "SNOWFLAKE_JWT"
  private_key       = file(var.private_key_file)
}
