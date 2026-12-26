select
    review_id,
    order_id,
    cast(review_score as integer) as review_score,
    review_comment_message as review_text,
    cast(review_creation_date as timestamp) as created_at,
    cast(_airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'order_reviews') }}
