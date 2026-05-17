# Findings

## Current focus

This folder holds planning notes for the project-wide MVP documentation and implementation roadmap.

## Epic 3 status

- Epic 3 listings domain is now complete for MVP.
- Repository, service, CRUD APIs, import skeleton, and audit trail are in place.
- Any further listing work should be treated as a new task or enhancement, not as unfinished Epic 3 baseline work.

## Key implementation notes

- Listing audit trail is best-effort and service-layer based.
- Import row-level audit was intentionally left out of the MVP scope for Epic 3.
- Super admin tenant-scoping behavior remains a separate design decision if future work needs cross-tenant listing access.

## Follow-up items

- If a future task needs cross-tenant listing access for `admin@realtor.ai`, revisit tenant scope guard in listing service.
- If a future task needs audit query APIs, add them as a dedicated observability task.

## TASK 4.3 research notes

### Current code state

- `app/models/client.py` already has `interaction_json` on `clients` and the `client_listings` relation for sent listings.
- `app/services/client.py` already writes best-effort `audit_logs` through `AuditDatabaseService` on create/update/delete.
- `app/repositories/audit_repository.py` already supports `log_action(...)` and `log_activity(...)`, but there is no client-specific activity history API yet.
- `app/api/routers/client.py` currently exposes CRUD + sent-listing helpers only; there are no note/timeline endpoints.
- `app/schemas/client.py` has no interaction/note-specific schema yet.

### Gaps to close for TASK 4.3

- Define a minimal interaction event contract for MVP, centered on note/call/email/message/follow-up.
- Add service methods to mutate `interaction_json` and append audit/activity records in a single client workflow.
- Decide whether notes live only inside `interaction_json` or also need a dedicated activity retrieval shape for the UI.
- Add router endpoints for note creation and history retrieval if MVP needs explicit client timeline access.
- Keep logging best-effort so audit/activity failures do not break the main client transaction unless product wants strict rollback.

### Recommended implementation direction

- Prefer extending the existing client service rather than adding a separate note service.
- Reuse `AuditDatabaseService` for structural audit and lightweight activity tracking.
- Keep tenant scoping and ownership checks in service methods, not in the router.
- Use `interaction_json` as the source of truth for the MVP timeline payload unless a dedicated note table becomes necessary later.

### Design decision for TASK 4.3

- MVP should treat client interactions as an append-only timeline embedded in `clients.interaction_json`.
- The first concrete shape can be a list such as `interaction_json.events`, each event carrying `type`, `content`, `actor_user_id`, `tenant_id`, `client_id`, and `created_at`.
- The existing `summary` field can remain a human-readable rollup; it should not be the source of truth for notes.
- A dedicated `GET /clients/{client_id}/activities` endpoint is only needed if the UI must render history separately from the client detail payload.
- If only one interaction endpoint is implemented for MVP, make it a write endpoint like `POST /clients/{client_id}/interactions` that appends an event and optionally updates `summary`.
- Structural audit should stay separate: `audit_logs` records object mutations, while `interaction_json` stores user-facing CRM history.

### Test work completed

- Added client router coverage for `POST /clients/{client_id}/interactions` and `GET /clients/{client_id}/timeline` in `app/test/test_client_router.py`.
- Verified the new tests with `python -m pytest -q app/test/test_client_router.py -q` because plain `pytest` could not import the local `app` package in this environment.
- Test coverage now checks the write path, the timeline read path, and that the response payload preserves interaction metadata.
- Implementation is now following this design: `POST /clients/{client_id}/interactions` to append events and `GET /clients/{client_id}/timeline` to read them.

### Implementation gaps found in code

- `app/services/client.py` has no helper for loading / mutating `interaction_json` safely, so the append logic would need to be added there.
- `app/repositories/client_repository.py` currently only supports CRUD and sent-listing reads; it has no method for interaction updates or history queries.
- `app/repositories/audit_repository.py` has `log_activity(...)`, but it currently instantiates `ActivityLog` with `meta_json`, which does not match the `metadata` column in `docs/database/schema.sql` and `app/models/audit.py`.
- `app/models/audit.py` defines `ActivityLog.meta_data = mapped_column("metadata", JSONB, ...)`, so the repository should write to `meta_data`/`metadata` consistently or it will fail at runtime.
- The current router `/clients` would only need one or two extra endpoints for MVP; avoid creating a full notes subsystem unless a product screen requires separate note management.
