-- Base schema of the globe + grid readiness product (Supabase / Postgres + PostGIS).
-- This database belongs to this product only (Vivek, 10 Dec 2026). Other products
-- keep their own database, store plant_id as a key, and read plants through the
-- plants/v1 API or MCP server (docs/contracts/plants-v1.md), never this database.

create extension if not exists postgis;

-- Every row in every layer says where it came from.
create table if not exists sources (
  source_id    text primary key,            -- e.g. 'gem-gipt', 'wri-gppd', 'osm-power', 'ecmwf-ifs', 'ctuil-margin'
  name         text not null,
  url          text not null,
  licence      text not null,               -- e.g. 'CC BY 4.0', 'ODbL 1.0'
  attribution  text not null,               -- text we must show in the app
  commercial_ok boolean,                    -- null = not yet confirmed
  checked_on   date not null
);

-- Plants: one row per plant (or phase) per source. Cross-source matches live in plant_links.
create table if not exists plants (
  plant_id        text primary key,         -- 'pl_' + sha1(source_id:source_ref)[:12], stable across reloads
  source_id       text not null references sources(source_id),
  source_ref      text not null,            -- the id the source uses
  name            text not null,
  country_code    char(3) not null,         -- ISO 3166-1 alpha-3
  state_code      text,                     -- ISO 3166-2 subdivision where known (e.g. 'IN-RJ')
  technology      text not null check (technology in ('solar','wind','hydro','storage','geothermal','biomass','other')),
  status          text not null default 'operating',  -- operating | construction | announced | retired
  capacity_ac_mw  double precision,
  capacity_dc_mwp double precision,
  connection      text check (connection in ('ists','state','distribution') or connection is null),
  commissioned_year int,
  geom            geography(point, 4326) not null,
  as_of           date not null,            -- date the source says the record is valid for
  loaded_at       timestamptz not null default now(),
  unique (source_id, source_ref)
);
create index if not exists plants_geom_idx on plants using gist (geom);
create index if not exists plants_country_tech_idx on plants (country_code, technology);

create table if not exists plant_links (
  plant_id_a text references plants(plant_id),
  plant_id_b text references plants(plant_id),
  method     text not null,                 -- 'distance+capacity', 'manual'
  confidence real not null,
  primary key (plant_id_a, plant_id_b)
);

-- Grid (OSM first). Lines and substations.
create table if not exists substations (
  substation_id text primary key,           -- 'ss_' + sha1(source_id:source_ref)[:12]
  source_id     text not null references sources(source_id),
  source_ref    text not null,
  name          text,
  country_code  char(3) not null,
  state_code    text,
  voltage_kv    int[],                       -- all voltage levels present
  operator      text,
  geom          geography(point, 4326) not null,
  as_of         date not null,
  unique (source_id, source_ref)
);
create index if not exists substations_geom_idx on substations using gist (geom);

create table if not exists lines (
  line_id      text primary key,
  source_id    text not null references sources(source_id),
  source_ref   text not null,
  name         text,
  country_code char(3),
  voltage_kv   int,
  circuits     int,
  geom         geography(linestring, 4326) not null,
  as_of        date not null,
  unique (source_id, source_ref)
);
create index if not exists lines_geom_idx on lines using gist (geom);

-- Live estimated output. Partition by month once it grows (plan for ~100k plants x 24 h).
create table if not exists live_output (
  plant_id    text not null references plants(plant_id),
  valid_at    timestamptz not null,          -- the hour the estimate is for (UTC)
  est_mw      real not null,
  est_cf      real not null,                 -- est_mw / capacity
  method      text not null,                 -- 'clearsky-v1' | 'ecmwf-ifs-v1' | 'gfs-v1'
  weather_run timestamptz,                   -- model run used, null for clear-sky
  primary key (plant_id, valid_at, method)
);

-- Country totals of the estimate vs a public reference, for the daily accuracy check.
create table if not exists live_output_checks (
  country_code char(3) not null,
  technology   text not null,
  day          date not null,
  est_mwh      double precision not null,
  ref_mwh      double precision,
  ref_source   text,
  pct_error    real,
  primary key (country_code, technology, day)
);
