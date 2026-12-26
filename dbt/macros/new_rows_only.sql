{# On an incremental run, keep only rows that Airbyte loaded recently. It looks back three
   days, in case related rows arrived in different syncs. The merge makes repeats harmless. #}
{% macro new_rows_only(loaded_at) -%}
    {% if is_incremental() -%}
    where {{ loaded_at }} >= (select max(loaded_at) from {{ this }}) - interval '3 days'
    {%- endif %}
{%- endmacro %}
