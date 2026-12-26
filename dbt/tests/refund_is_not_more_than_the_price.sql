select r.return_id, r.refund_amount, i.price
from {{ ref('stg_returns') }} as r
inner join {{ ref('stg_order_items') }} as i
    on r.order_id = i.order_id and r.order_item_id = i.order_item_id
where r.refund_amount > i.price
