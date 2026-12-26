select
    order_id,
    device_id,
    ip_address,
    card_fingerprint,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'checkout_sessions') }}
