-- Every return, with the reason picked from the list next to the reason the AI read in the text
select
    r.return_id,
    r.order_id,
    r.person_id,
    r.seller_id,
    r.category,
    r.reason_code as picked_reason,
    l.reason as ai_reason,
    r.reason_code = l.reason as reasons_match,
    l.pushes_for_refund,
    r.reason_text,
    r.refund_amount,
    r.is_flagged,
    r.requested_at
from {{ ref('fct_return_risk') }} as r
left join {{ source('llm', 'message_labels') }} as l on r.reason_text = l.message_text
