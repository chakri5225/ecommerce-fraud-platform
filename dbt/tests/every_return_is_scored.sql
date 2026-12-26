-- Catches rows that an incremental run skipped or left out of date
select s.return_id
from {{ ref('stg_returns') }} as s
left join {{ ref('fct_return_risk') }} as f on s.return_id = f.return_id
where f.return_id is null or f.return_status <> s.return_status
