#!/bin/sh
# Makes the key pair Airbyte uses to sign in to Snowflake, and a setup script with
# the public half filled in. The private half stays in snowflake/keys, which Git ignores.
set -eu
cd /snowflake
mkdir -p keys
if [ -f keys/private_key.p8 ]; then
  echo "Using the key you already have."
else
  openssl genrsa 2048 2>/dev/null | openssl pkcs8 -topk8 -inform PEM -nocrypt -out keys/private_key.p8
fi
public_key=$(openssl rsa -in keys/private_key.p8 -pubout 2>/dev/null | grep -v '^-----' | tr -d '\r\n')
sed -e "s|__PUBLIC_KEY__|$public_key|" -e '2,3d' setup.template.sql > keys/setup.sql
sed -i '1a -- Made by the snowflake-keys command. Paste all of it into a Snowflake SQL worksheet.' keys/setup.sql
echo "Made snowflake/keys/setup.sql       paste this into Snowflake"
echo "Made snowflake/keys/private_key.p8  paste this into Airbyte, and never share it"
