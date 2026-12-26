select
    order_id,
    cast(payment_sequential as integer) as payment_sequential,
    payment_type,
    cast(payment_installments as integer) as payment_installments,
    cast(payment_value as numeric(10, 2)) as payment_value,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'order_payments') }}
