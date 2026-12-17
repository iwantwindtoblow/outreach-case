-- One row per business with all related data collapsed into arrays / JSON.
-- Use from the notebook:  pd.read_sql("select * from business_full", engine)
-- Re-apply after editing:  run this file against DATABASE_URL (create or replace keeps it idempotent).
-- security_invoker: the view obeys the caller's row-level security (otherwise it would expose
-- everything, incl. sole-proprietor IDs, through the publishable API key).

drop view if exists business_full;
create view business_full with (security_invoker = true) as
select
  b.*,

  -- primary activity as plain columns (easy to group by)
  pk.kved_code                                   as primary_kved,
  pk.name                                        as primary_kved_name,
  pk.section                                     as primary_section,

  -- all KVED codes
  (select json_agg(json_build_object('code', k.code, 'name', k.name,
                                     'section', k.section, 'primary', bk.is_primary)
                   order by bk.position)
     from business_kved bk join kved k on k.code = bk.kved_code
    where bk.bd_id = b.bd_id)                    as kved,

  (select json_agg(json_build_object('kind', ba.kind, 'raw', a.raw, 'postcode', a.postcode,
                                     'oblast', a.oblast, 'settlement', a.settlement,
                                     'street', a.street_line))
     from business_addresses ba join addresses a on a.id = ba.address_id
    where ba.bd_id = b.bd_id)                    as addresses,

  (select array_agg(p.number order by bp.position)
     from business_phones bp join phones p on p.id = bp.phone_id
    where bp.bd_id = b.bd_id and bp.kind = 'phone') as phones,

  (select array_agg(p.number order by bp.position)
     from business_phones bp join phones p on p.id = bp.phone_id
    where bp.bd_id = b.bd_id and bp.kind = 'fax')   as faxes,

  (select array_agg(e.email order by be.position)
     from business_emails be join emails e on e.id = be.email_id
    where be.bd_id = b.bd_id)                    as emails,

  (select json_agg(json_build_object('url', w.url, 'type', w.type) order by bw.position)
     from business_websites bw join websites w on w.id = bw.website_id
    where bw.bd_id = b.bd_id)                    as websites,

  (select w.url from business_websites bw join websites w on w.id = bw.website_id
    where bw.bd_id = b.bd_id and w.type = 'home'
    order by bw.position limit 1)                as home_website,

  (select json_agg(json_build_object('day', h.weekday, 'opens', h.opens, 'closes', h.closes)
                   order by h.weekday)
     from business_hours h where h.bd_id = b.bd_id) as hours

from businesses b
left join lateral (
  select bk.kved_code, k.name, k.section
  from business_kved bk join kved k on k.code = bk.kved_code
  where bk.bd_id = b.bd_id and bk.is_primary
  limit 1
) pk on true;
