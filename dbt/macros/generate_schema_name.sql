{# Use STAGING, MARTS and so on as they are, instead of dbt's default DEV_STAGING. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ (custom_schema_name or target.schema) | trim }}
{%- endmacro %}
