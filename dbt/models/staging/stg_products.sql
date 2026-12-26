select
    p.product_id,
    -- Two real categories have no English name, and some products have no category
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as category,
    -- A few real products weigh 0, which means the weight is not known
    cast(nullif(p.product_weight_g, 0) as integer) as weight_g,
    cast(p._airbyte_extracted_at as timestamp) as loaded_at
from {{ source('shop', 'products') }} as p
left join {{ source('shop', 'category_translation') }} as t
    on p.product_category_name = t.product_category_name
