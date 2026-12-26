{{ config(materialized='incremental', unique_key=['order_id', 'seller_id'], incremental_strategy='merge') }}

-- Every order, once per seller in it, with signs that the seller bought from itself
with orders as (
    select
        i.order_id,
        i.seller_id,
        i.person_id,
        i.device_id,
        i.ip_address,
        i.order_status,
        i.ordered_at,
        sum(i.price) as amount
    from {{ ref('int_order_items') }} as i
    group by i.order_id, i.seller_id, i.person_id, i.device_id, i.ip_address, i.order_status, i.ordered_at
),

history as (
    select
        orders.*,
        count(*) over (
            partition by person_id, seller_id order by ordered_at, order_id
        ) - 1 as earlier_orders_same_seller
    from orders
),

rules as (
    select
        h.*,
        o.loaded_at,
        coalesce(h.device_id = l.device_id, false) as is_seller_device,
        coalesce(h.ip_address = l.ip_address, false) as is_seller_ip,
        h.earlier_orders_same_seller >= {{ var('repeat_orders_same_seller') }} as is_repeat_buyer
    from history as h
    inner join {{ ref('stg_orders') }} as o on h.order_id = o.order_id
    left join {{ ref('stg_seller_logins') }} as l on h.seller_id = l.seller_id
)

select
    order_id,
    seller_id,
    person_id,
    order_status,
    amount,
    earlier_orders_same_seller,
    is_seller_device,
    is_seller_ip,
    is_repeat_buyer,
    is_seller_device or is_seller_ip or is_repeat_buyer as is_flagged,
    ordered_at,
    loaded_at
from rules
{{ new_rows_only('loaded_at') }}
