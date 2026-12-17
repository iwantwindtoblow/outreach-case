-- Tables that hold computed analysis results, so the notebook never has to recompute them.
-- Idempotent: safe to run again. RLS on with no policies = invisible to the publishable key.

create extension if not exists vector with schema extensions;

-- one embedding per business per model
create table if not exists business_embeddings (
  bd_id      bigint not null references businesses on delete cascade,
  model      text   not null,                 -- e.g. 'intfloat/multilingual-e5-base'
  doc        text,                            -- the exact text that was embedded
  embedding  extensions.vector(768) not null,
  created_at timestamptz not null default now(),
  primary key (bd_id, model)
);

-- cluster assignment + 2-D map position per business, per clustering run
create table if not exists business_clusters (
  run    text   not null,                     -- e.g. 'e5base_km25'
  bd_id  bigint not null references businesses on delete cascade,
  km     smallint,                            -- k-means label
  ward   smallint,                            -- agglomerative (ward) label
  hdb    smallint,                            -- hdbscan label, -1 = unassigned
  x      real,                                -- 2-D UMAP coordinates for plotting
  y      real,
  primary key (run, bd_id)
);

-- human/LLM description of each cluster
create table if not exists cluster_labels (
  run            text not null,
  method         text not null,               -- 'km' | 'hdb' | 'ward'
  cluster        smallint not null,
  name           text,
  description    text,
  business_model text,
  offer_class    text,
  coherence      smallint,
  labelled_by    text,                        -- model or person that wrote the label
  primary key (run, method, cluster)
);

-- small computed results (metric sweeps, comparisons) as JSON
create table if not exists analysis_artifacts (
  key        text primary key,
  value      jsonb not null,
  created_at timestamptz not null default now()
);

alter table business_embeddings enable row level security;
alter table business_clusters   enable row level security;
alter table cluster_labels      enable row level security;
alter table analysis_artifacts  enable row level security;
