{# classify.py saves the AI's answers here. Making the table first lets dbt build before
   the AI has run even once. #}
{% macro create_message_labels() -%}
    create table if not exists {{ target.database }}.LLM.MESSAGE_LABELS (
        message_text varchar, reason varchar, pushes_for_refund boolean, model varchar, labelled_at timestamp
    )
{%- endmacro %}
