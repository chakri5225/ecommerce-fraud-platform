select
    seller_id,
    device_id,
    ip_address,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'seller_logins') }}
