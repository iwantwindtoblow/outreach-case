-- Schema for businesses parsed from ua-region.com.ua (Ukrainian page: /{code})
-- NOTE: business_id holds РНОКПП for sole proprietors (personal data) —
--       enable row-level security before exposing anything via the publishable key.

-- ============ reference ============
create table kved (
  code     text primary key,               -- '20.30'
  name     text not null,
  section  char(1) not null                -- A..U
);

-- ============ core ============
create table businesses (
  bd_id              bigserial primary key,
  business_id        text unique,           -- EDRPOU / РНОКПП as text (leading zeros); NULL for 4000000xxx
  business_id_type   text check (business_id_type in ('edrpou','rnokpp')),
  source_id          text not null unique,  -- site code incl. 4000000xxx, for re-fetching
  source_url         text not null,
  name               text not null,         -- display name
  legal_name         text,
  legal_form         text,                  -- ТОВ, ПП, АТ, ФОП…
  status             text check (status in ('registered','terminating','terminated','other')),
  status_raw         text,                  -- original Ukrainian wording
  head_name          text,
  head_role          text,                  -- директор, власник, співвласник…
  headcount          int,
  company_size_class text,                  -- undecided for now
  founded_year       smallint,
  registration_date  date,
  source_updated_on  date,                  -- the site's "Дата оновлення"
  activities_text    text,                  -- NULL on basic pages
  about_text         text,
  keywords           text[],
  trade_marks        text[],
  plan_tier          text,                  -- effective | optimal | gold | vip | NULL (no badge)
  accountant_name    text,
  rating_points      smallint,              -- site's "Рейтинг компанії N пунктів"
  reviews_count      int,
  reviews_avg        numeric(2,1),
  branches_text      text,                  -- "Філії та представництва", free text
  logo_url           text,
  photo_url          text,
  tags               text[],                -- tag cloud links (differs from keywords)
  import_countries   text,
  export_countries   text,
  quality_standards  text,
  scraped_at         timestamptz not null default now()
);

create table business_kved (
  bd_id      bigint references businesses on delete cascade,
  kved_code  text references kved,
  is_primary boolean not null default false,
  position   smallint,
  primary key (bd_id, kved_code)
);

-- ============ addresses (shared) ============
create table addresses (
  id              bigserial primary key,
  raw             text not null,            -- full string; NOT unique: each business owns its rows
  postcode        text,
  oblast          text,                     -- NULL for Kyiv city
  raion           text,
  settlement_type text,                     -- м., с., смт, с-ще
  settlement      text,
  street_line     text,
  lat             double precision,         -- geocoded later
  lon             double precision
);

create table business_addresses (
  bd_id      bigint references businesses on delete cascade,
  address_id bigint references addresses,
  kind       text check (kind in ('actual','legal','postal','single')),
  primary key (bd_id, kind)
);

-- ============ contacts (shared) ============
create table phones (
  id     bigserial primary key,
  number text not null unique               -- E.164, from the tel: link
);

create table business_phones (
  bd_id    bigint references businesses on delete cascade,
  phone_id bigint references phones,
  kind     text not null default 'phone' check (kind in ('phone','fax')),
  position smallint,
  primary key (bd_id, phone_id, kind)
);

create table emails (
  id    bigserial primary key,
  email text not null unique                -- lowercased
);

create table business_emails (
  bd_id    bigint references businesses on delete cascade,
  email_id bigint references emails,
  position smallint,
  primary key (bd_id, email_id)
);

create table websites (
  id   bigserial primary key,
  url  text not null unique,
  type text not null                        -- home | instagram | facebook | telegram | youtube | other
);

create table business_websites (
  bd_id      bigint references businesses on delete cascade,
  website_id bigint references websites,
  position   smallint,
  primary key (bd_id, website_id)
);

-- ============ extras ============
create table business_hours (
  bd_id   bigint references businesses on delete cascade,
  weekday smallint check (weekday between 1 and 7),
  opens   time,
  closes  time,
  primary key (bd_id, weekday)
);

create table business_reviews (
  id           bigserial primary key,
  bd_id        bigint references businesses on delete cascade,
  author       text,
  published_on date,
  rating       smallint check (rating between 1 and 5),
  body         text
);

-- ============ crawl / debugging ============
create table raw_pages (
  source_id   text primary key,
  url         text not null,
  http_status int,
  html_gz     bytea,
  fetched_at  timestamptz not null default now(),
  parsed_ok   boolean,
  parse_error text
);

-- ============ indexes on foreign keys (for reverse lookups) ============
create index on business_kved      (kved_code);
create index on business_addresses (address_id);
create index on business_phones    (phone_id);
create index on business_emails    (email_id);
create index on business_websites  (website_id);
create index on business_reviews   (bd_id);
create index on addresses          (oblast, settlement);
create index on addresses          (raw);

-- ============ derived (disabled for now) ============
-- create view business_classes as
-- with agg as (
--   select b.bd_id,
--          count(distinct ba.address_id) as n_addresses,
--          count(distinct a.oblast)      as n_oblasts,
--          (select count(*) from business_kved k where k.bd_id = b.bd_id) as n_kved
--   from businesses b
--   left join business_addresses ba on ba.bd_id = b.bd_id
--   left join addresses a           on a.id     = ba.address_id
--   group by b.bd_id
-- )
-- select b.bd_id,
--        k.section as core_operations_class,
--        case when agg.n_oblasts >= 3                        then 'national'
--             when agg.n_oblasts = 2 or agg.n_addresses >= 3 then 'regional'
--             else 'local' end as scale_of_operation,      -- placeholder thresholds
--        agg.n_addresses, agg.n_oblasts, agg.n_kved
-- from businesses b
-- join agg using (bd_id)
-- left join business_kved bk on bk.bd_id = b.bd_id and bk.is_primary
-- left join kved k           on k.code   = bk.kved_code;

-- ============ later: embeddings ============
-- create extension if not exists vector;
-- create table business_embeddings (
--   bd_id      bigint primary key references businesses on delete cascade,
--   model      text not null,
--   embedding  vector(1536),
--   created_at timestamptz not null default now()
-- );
-- create index on business_embeddings using hnsw (embedding vector_cosine_ops);
