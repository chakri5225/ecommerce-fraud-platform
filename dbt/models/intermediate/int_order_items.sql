-- One row per item sold, with who bought it, from whom, and on which device
select
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    i.price,
    p.category,
    p.weight_g,
    c.person_id,
    s.device_id,
    s.ip_address,
    s.card_fingerprint,
    o.order_status,
    o.ordered_at,
    o.delivered_at
from {{ ref('stg_order_items') }} as i
inner join {{ ref('stg_orders') }} as o on i.order_id = o.order_id
inner join {{ ref('stg_customers') }} as c on o.customer_id = c.customer_id
left join {{ ref('stg_products') }} as p on i.product_id = p.product_id
left join {{ ref('stg_checkout_sessions') }} as s on i.order_id = s.order_id
