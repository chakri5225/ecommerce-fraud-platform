{{ config(severity='warn') }}

-- Some real Olist orders were paid with a different total. That is worth knowing, not a failure.
with items as (
    select order_id, sum(price + freight_value) as item_total
    from {{ ref('stg_order_items') }}
    group by order_id
),

payments as (
    select order_id, sum(payment_value) as paid
    from {{ ref('stg_order_payments') }}
    group by order_id
)

select i.order_id, i.item_total, p.paid
from items as i
inner join payments as p on i.order_id = p.order_id
where abs(i.item_total - p.paid) > 1
