#!/bin/sh
# Makes the keys that Airbyte, dbt, Terraform and Power BI use to sign in to Snowflake, and setup
# scripts with the public halves filled in. Everything goes to snowflake/keys, which Git ignores.
set -eu
cd /snowflake
mkdir -p keys

make_key() {  # private key file
  if [ -f "keys/$1" ]; then
    echo "$1: using the key you already have"
  else
    openssl genrsa 2048 2>/dev/null | openssl pkcs8 -topk8 -inform PEM -nocrypt -out "keys/$1"
    echo "$1: made a new key"
  fi
  public_key=$(openssl rsa -in "keys/$1" -pubout 2>/dev/null | grep -v '^-----' | tr -d '\r\n')
}

make() {  # private key file, template, setup script
  make_key "$1"
  {
    echo "-- Paste all of this into a Snowflake SQL worksheet and run it."
    sed -e '/^USE ROLE/,$!d' -e "s|__PUBLIC_KEY__|$public_key|" "$2"
  } > "keys/$3"
}

make private_key.p8 setup.template.sql setup.sql
make dbt_key.p8 dbt_setup.template.sql dbt_setup.sql
make terraform_key.p8 terraform_setup.template.sql terraform_setup.sql

# Power BI's login is made by Terraform, which reads the public half from this file
make_key report_key.p8
echo "$public_key" > keys/report_key.pub

# Airflow runs as an ordinary user, not as root. It reads dbt's key through its group.
chmod 640 keys/dbt_key.p8

echo
echo "Scripts for Snowflake, in snowflake/keys: setup.sql (Airbyte), dbt_setup.sql (dbt),"
echo "terraform_setup.sql (Terraform). Terraform makes the login for Power BI."
echo "Never share the .p8 files."
