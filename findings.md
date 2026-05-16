# Findings — TASK 3.3 Import listing ban đầu

## Context reviewed

- Epic 3 detailed plan confirms TASK 3.3 is the import pipeline for initial listing ingestion.
- API inventory already includes `POST /listings/import` and import job endpoints, but they are marked as not yet implemented.
- Current listing domain already has ORM support for `ImportJob`, plus repository/service around `Listing`.

## Current codebase observations

- `app/models/listing.py` includes:
  - `Listing`
  - `ImportJob`
- `app/repositories/listing_repository.py` currently exposes CRUD/query methods for listings and basic import-job queries:
  - `find_import_job`
  - `list_import_jobs`
- `app/services/listing.py` currently handles listing CRUD only and does not yet expose import workflow logic.
- `app/schemas/listing.py` currently exposes listing create/update/list filters only; there is no import request/response schema yet.
- Need to inspect router wiring to see whether import endpoints already exist or need to be added to `app/api/routers/listing.py`.

## Preliminary direction

- MVP import should likely be JSON payload–based first, because it is the smallest shape that can be implemented without adding file upload complexity.
- The existing `ImportJob` model suggests a job-like record can be created even for synchronous import requests.
- Import must default tenant from current user context and must not accept cross-tenant writes.

## Open questions

- Does `app/api/routers/listing.py` already have placeholders for import endpoints?
- Are there any existing file upload or background job abstractions in `app/` that should be reused?
- Should the import endpoint create an `ImportJob` row immediately and process rows synchronously, or only return a validation report for MVP?
