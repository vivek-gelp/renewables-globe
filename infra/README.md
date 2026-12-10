# infra

## Purpose

Hosting, environments and monitoring notes. The workflows themselves live in `.github/workflows/` (GitHub requires that path).

## Inputs

Repository secrets: VERCEL_TOKEN, SUPABASE_URL, SUPABASE_SERVICE_KEY (none set yet).

## Outputs

Vercel project for apps/web, Supabase project for data/schema.

## How to run and test

See the workflows: `ci.yml` (every PR), `refresh-data.yml` (daily and on demand).

## Depends on

GitHub Actions, Vercel, Supabase.

## How it fails

A red workflow emails the repo owner. Data jobs fail closed: the last good data stays served.

## Data freshness

n/a

## Owner and status

Vivek decides. Status: draft.
