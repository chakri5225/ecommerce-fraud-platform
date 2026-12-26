-- One row per return, with what was known about the customer at the moment of the request.
-- Nothing from later is used, because a real fraud check could not know it either.
with returns as (
    select
        r.return_id,
        r.order_id,
        r.order_item_id,
        i.person_id,
        i.seller_id,
        i.device_id,
        i.category,
        r.reason_code,
        r.reason_text,
        r.return_status,
        r.refund_amount,
        r.received_weight_g,
        i.weight_g as expected_weight_g,
        r.received_weight_g / nullif(i.weight_g, 0) as weight_ratio,
        r.requested_at,
        r.updated_at,
        r.loaded_at,
        count(*) over (
            partition by i.person_id order by r.requested_at, r.return_id
        ) - 1 as earlier_returns,
        sum(case when r.reason_code = 'not_received' then 1 else 0 end) over (
            partition by i.person_id order by r.requested_at, r.return_id
        ) - case when r.reason_code = 'not_received' then 1 else 0 end as earlier_not_received_claims
    from {{ ref('stg_returns') }} as r
    inner join {{ ref('int_order_items') }} as i
        on r.order_id = i.order_id and r.order_item_id = i.order_item_id
),

items_by_then as (
    select r.return_id, count(*) as items_delivered
    from returns as r
    inner join {{ ref('int_order_items') }} as i
        on r.person_id = i.person_id and i.delivered_at <= r.requested_at
    group by r.return_id
),

people_by_then as (
    select r.return_id, count(*) as people_on_device
    from returns as r
    inner join {{ ref('int_device_people') }} as d
        on r.device_id = d.device_id and d.first_used_at <= r.requested_at
    group by r.return_id
)

select
    r.*,
    coalesce(i.items_delivered, 0) as items_delivered,
    -- Leave out the item being returned now, to see the habit before this request
    r.earlier_returns / nullif(i.items_delivered - 1, 0) as earlier_return_rate,
    coalesce(p.people_on_device, 0) as people_on_device
from returns as r
left join items_by_then as i on r.return_id = i.return_id
left join people_by_then as p on r.return_id = p.return_id
