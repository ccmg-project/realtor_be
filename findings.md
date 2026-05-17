# Findings — TASK 3.4 Audit trail cho thay đổi listings

## Context reviewed

- Epic 3 detailed plan defines TASK 3.4 as audit trail synchronization for listing changes.
- API inventory confirms listing change operations should be observable and that audit logs are a first-class MVP capability.
- Current codebase already has a dedicated audit domain:
  - `app/models/audit.py` defines `AuditLog` and `ActivityLog`
  - `app/repositories/audit_repository.py` defines `AuditDatabaseService`

## Current codebase observations

- `app/services/listing.py` is the central mutation layer and already contains these write operations:
  - `create_listing`
  - `update_listing`
  - `update_listing_status`
  - `delete_listing`
  - import paths (`import_listings`, `import_listings_from_excel`, `_import_row`) that may also mutate listings, but are out of scope for per-row audit in this phase.
- `AuditDatabaseService.log_action(...)` already accepts everything required for listing audit:
  - `action`
  - `resource_type`
  - `resource_id`
  - `tenant_id`
  - `actor_user_id`
  - `before`
  - `after`

## Finalized implementation direction

- Reuse `AuditDatabaseService` directly from listing service.
- Keep the router thin; no audit logic in router.
- Use compact snapshots instead of full ORM dumps to keep audit rows readable.
- Use a small helper to normalize listing state into JSON-safe audit payloads.
- Best-effort audit semantics:
  - if the audit write fails, do not block the main listing write path
  - capture the failure in progress notes / logs for later follow-up

## Finalized event taxonomy

- `listing.created`
- `listing.updated`
- `listing.status_changed`
- `listing.deleted`

## Finalized payload shape

Each audit record should minimally include:

- `tenant_id`
- `actor_user_id`
- `resource_type = "listing"`
- `resource_id`
- `action`
- `before` snapshot
- `after` snapshot

Recommended snapshot fields:

- `id`
- `tenant_id`
- `title`
- `price`
- `area`
- `listing_type`
- `property_type`
- `status`
- `address_text`
- `owner_user_id`
- `created_by`
- `updated_by`
- `deleted_at`
- `updated_at`

## Open implementation detail to verify while coding

- `app/repositories/audit_repository.py` currently constructs `ActivityLog` with `meta_json=...`, but the ORM model uses `meta_data` mapped to the `metadata` column. If this path is used later, it will need a cleanup. For TASK 3.4 itself, we only need `AuditLog` writes.
