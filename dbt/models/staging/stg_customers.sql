-- Olist makes a new customer_id for every order. person_id is the actual person.
select
    customer_id,
    customer_unique_id as person_id,
    customer_zip_code_prefix as zip_code_prefix,
    lower(trim(customer_city)) as city,
    upper(trim(customer_state)) as state,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'customers') }}
