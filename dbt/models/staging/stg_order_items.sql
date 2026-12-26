select
    order_id,
    cast(order_item_id as integer) as order_item_id,
    product_id,
    seller_id,
    cast(price as numeric(10, 2)) as price,
    cast(freight_value as numeric(10, 2)) as freight_value,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'order_items') }}
