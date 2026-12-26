select
    return_id,
    order_id,
    cast(order_item_id as integer) as order_item_id,
    reason_code,
    reason_text,
    return_status,
    cast(refund_amount as numeric(10, 2)) as refund_amount,
    cast(received_weight_g as integer) as received_weight_g,
    cast(requested_at as timestamp) as requested_at,
    cast(received_at as timestamp) as received_at,
    cast(refunded_at as timestamp) as refunded_at,
    cast(updated_at as timestamp) as updated_at,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'returns') }}
