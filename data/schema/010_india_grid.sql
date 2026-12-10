-- India deep layer: CTUIL connection margins and readiness. The paid layer.

-- One row per published CTUIL document (monthly sheet or irregular declaration).
create table if not exists ctuil_declarations (
  declaration_id text primary key,          -- 'ctuil_' + sha1(url)[:12]
  url            text not null unique,
  title          text not null,
  kind           text not null,              -- 'summary' | 're-ss-margin' | 'non-re-ss-margin' | 'annex-c' | 'other'
  as_of          date,                        -- "as on" date printed in the document
  published_on   date,
  sha256         text not null,               -- of the stored PDF, so every number can be re-checked
  storage_path   text not null,               -- where the archived PDF lives (bucket path)
  parsed_with    text,                         -- parser version
  fetched_at     timestamptz not null default now()
);

-- CTUIL substation names, mapped to a grid substation where we can.
create table if not exists ctuil_substations (
  ctuil_ss_id   text primary key,             -- normalised name key, e.g. 'bhadla-ii-ps'
  display_name  text not null,
  region        text,                          -- NR, WR, SR, ER, NER
  state_code    text,
  substation_id text references substations(substation_id),  -- null until matched
  match_method  text,                          -- 'ctuil-coordinates' | 'osm-name+distance' | 'manual'
  match_confidence real,
  geom          geography(point, 4326)
);

-- One row per substation per declaration. Every number points to its page.
create table if not exists ctuil_margins (
  declaration_id text not null references ctuil_declarations(declaration_id),
  ctuil_ss_id    text not null references ctuil_substations(ctuil_ss_id),
  voltage_kv     int,
  margin_solar_mw     real,                    -- solar-hour margin (format since Aug 2026)
  margin_nonsolar_mw  real,                    -- non-solar-hour margin
  margin_total_mw     real,                    -- single margin (older format)
  granted_mw     real,
  under_process_mw real,
  bays_free      int,
  remarks        text,
  page           int not null,
  row_text       text not null,                -- raw row as extracted, for audit
  primary key (declaration_id, ctuil_ss_id, voltage_kv)
);

-- Watches for change alerts (paid).
create table if not exists watches (
  user_id     uuid not null,
  ctuil_ss_id text not null references ctuil_substations(ctuil_ss_id),
  created_at  timestamptz not null default now(),
  primary key (user_id, ctuil_ss_id)
);
