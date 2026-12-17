-- Prep for the first load (2026-11-30)

-- Each business keeps its own address rows (same text can be different branches), so no dedup.
alter table addresses drop constraint if exists addresses_raw_key;
create index if not exists addresses_raw_idx on addresses (raw);

-- Extra fields the profile pages carry
alter table businesses
  add column if not exists accountant_name   text,
  add column if not exists rating_points     smallint,       -- site's "Рейтинг компанії N пунктів"
  add column if not exists reviews_count     int,
  add column if not exists reviews_avg       numeric(2,1),
  add column if not exists branches_text     text,           -- "Філії та представництва", free text
  add column if not exists logo_url          text,
  add column if not exists photo_url         text,
  add column if not exists tags              text[],         -- tag cloud links (differs from keywords)
  add column if not exists import_countries  text,
  add column if not exists export_countries  text,
  add column if not exists quality_standards text;
