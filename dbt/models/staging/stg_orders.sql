select
    order_id,
    customer_id,
    order_status,
    cast(order_purchase_timestamp as timestamp) as ordered_at,
    cast(order_approved_at as timestamp) as approved_at,
    cast(order_delivered_carrier_date as timestamp) as shipped_at,
    cast(order_delivered_customer_date as timestamp) as delivered_at,
    cast(order_estimated_delivery_date as timestamp) as estimated_delivery_at,
    cast(updated_at as timestamp) as updated_at,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'orders') }}
