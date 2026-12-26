-- Prepares this database for Airbyte. Safe to run more than once.
\set ON_ERROR_STOP on
\set QUIET on
\pset pager off
\pset footer off
SET client_min_messages = warning;

-- 1. A login for Airbyte. It can read the shop tables, but not change them,
--    and it cannot see the answer key in the lab schema.
SELECT 'CREATE ROLE airbyte LOGIN REPLICATION'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'airbyte') \gexec
GRANT USAGE ON SCHEMA shop TO airbyte;
GRANT SELECT ON ALL TABLES IN SCHEMA shop TO airbyte;
ALTER DEFAULT PRIVILEGES IN SCHEMA shop GRANT SELECT ON TABLES TO airbyte;

-- 2. A replication slot: Postgres's bookmark of the last change Airbyte has read.
--    Postgres keeps every change after the bookmark until Airbyte collects it.
SELECT 'DO $$ BEGIN PERFORM pg_create_logical_replication_slot(''airbyte_slot'', ''pgoutput''); END $$'
WHERE NOT EXISTS (SELECT 1 FROM pg_replication_slots WHERE slot_name = 'airbyte_slot') \gexec

\echo
\echo 'Choose a password for the airbyte login (letters and numbers).'
\echo 'Nothing shows while you type. That is normal.'
\password airbyte
\echo
\echo 'Ready for Airbyte:'
SELECT (SELECT count(*) FROM pg_publication_tables WHERE pubname = 'shop_publication') AS tables_to_copy,
       (SELECT slot_name FROM pg_replication_slots WHERE slot_name = 'airbyte_slot') AS bookmark,
       (SELECT rolpassword IS NOT NULL FROM pg_authid WHERE rolname = 'airbyte') AS password_is_set;
