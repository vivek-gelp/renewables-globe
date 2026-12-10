# infra

## Purpose

Hosting, environments and monitoring notes. The workflows themselves live in `.github/workflows/` (GitHub requires that path).

## Inputs

Vercel env: VITE_REPORT_EMAIL (address for wrong-data reports; the link is hidden when unset). Later: SUPABASE_URL, SUPABASE_SERVICE_KEY. None set yet.

## Outputs

Vercel project for apps/web, Supabase project for data/schema.

## How to run and test

See `.github/workflows/ci.yml` (every PR). Scheduled data workflows arrive with milestones 1 and 2.

## Depends on

GitHub Actions, Vercel, Supabase.

## How it fails

A red workflow emails the repo owner. Data jobs fail closed: the last good data stays served.

## Data freshness

n/a

## Owner and status

Vivek decides. Status: draft.
