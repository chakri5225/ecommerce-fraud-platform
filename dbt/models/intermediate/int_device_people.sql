-- Which people have used which device, and since when
select
    s.device_id,
    c.person_id,
    min(o.ordered_at) as first_used_at
from {{ ref('stg_checkout_sessions') }} as s
inner join {{ ref('stg_orders') }} as o on s.order_id = o.order_id
inner join {{ ref('stg_customers') }} as c on o.customer_id = c.customer_id
group by s.device_id, c.person_id
