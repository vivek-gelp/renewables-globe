# schema

## Purpose

Postgres + PostGIS tables for Supabase. `001_base.sql` is the shared base (sources, plants, substations, lines, live output); `010_india_grid.sql` is the paid India layer (CTUIL declarations, margins, watches).

## Inputs

Nothing at runtime; applied as migrations.

## Outputs

Tables used by services/api and the jobs. Other product repos mirror the plants column names.

## How to run and test

Apply with the Supabase CLI or `psql -f`. A schema test is added with the first Supabase project.

## Depends on

Postgres 15+, PostGIS.

## How it fails

Migration errors show the failing statement; check extension `postgis` is enabled first.

## Data freshness

n/a

## Owner and status

Vivek decides. Status: draft, not yet applied.
