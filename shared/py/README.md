# py

## Purpose

Small helpers used by many folders: stable ids, name normalisation, country codes, line simplification and compact line text.

## Inputs

n/a

## Outputs

Functions imported by sources, layers and features.

## How to run and test

`python -m pytest shared/py`.

## Depends on

Python standard library; numpy for `geo.py`.

## How it fails

A change to `name_key` changes CTUIL ids; re-run matching and check the test cases first.

## Data freshness

n/a

## Owner and status

Vivek decides. Status: live.
