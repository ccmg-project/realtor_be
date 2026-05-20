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

- `app/models/client.py` already has `interaction_json` on the `clients` table and the `client_listings` relation for sent listings.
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

- `app/services/client.py` now exposes client CRUD, sent-listing helpers, relation link/unlink, and interaction timeline access.
- `app/repositories/client_repository.py` now supports CRUD, sent-listing reads, relation create/remove, and interaction JSON append/read helpers.
- There is still no dedicated repository/service for `client_listings`, but TASK 4.4 does not need one for MVP because the existing client service owns the workflow.
- Search domain currently stores `search_queries` and `search_feedback`, but there is no client-context builder outside the client service; `get_client_context(...)` now covers the MVP case.
- `app/api/routers/client.py` now exposes the relation write helpers and the client context endpoint alongside the existing listing read endpoints.
- The current design matches the Epic 4 direction of reusing `client_listings`, `preference_json`, and `interaction_json`, so the main work for TASK 4.4 is complete for MVP.

### TASK 4.4 verification notes

- Added service methods to link and unlink `client_listings`.
- Added `GET /clients/{client_id}/context` for search/chat reuse.
- Added router tests for link/unlink/context and kept the existing CRUD/listing tests passing.
- Verified with `python -m pytest -q app/test/test_client_router.py` → `44 passed`.
- Remaining work for future epic expansion: richer search/chat integration and any listing-centric reverse lookup endpoint, if product later asks for it.

## TASK 5.4 research notes

### Current code state

- `app/repositories/listing_repository.py` is already the primary read source for search results through `list_by_tenant(...)`.
- `app/services/search.py` already routes all search reads through `ListingDatabaseService`; it does not query ORM directly.
- `app/schemas/search.py` already defines a compact read-model via `SearchResultItem` with `from_attributes=True`.
- `app/api/routers/search.py` remains thin and only delegates to the service.
- `app/repositories/search_repository.py` only handles logs/feedback and is not used as a search source.

### Gaps to close for TASK 5.4

- Confirm whether the existing `SearchResultItem` is enough as the reusable read-model for Epic 6.
- Decide whether to extract a small mapping helper for `Listing -> SearchResultItem` to avoid repeating `model_validate(...)` patterns later.
- Verify that all search paths go through `ListingDatabaseService.list_by_tenant(...)` so tenant scope and soft-delete enforcement remain centralized.
- Decide whether an explicit search source abstraction is needed now or whether the repository boundary is already sufficient for MVP.
- If Epic 6 needs reuse across search/chat, define the contract for summary/context objects now even if the implementation stays small.

### Recommended implementation direction

- Keep `ListingDatabaseService` as the authoritative search source for MVP.
- Keep the router thin and preserve service-layer orchestration.
- Prefer a small helper/DTO rather than a large abstraction unless a concrete second source appears.
- Keep soft-delete and tenant scoping enforced in repository/service logic, not in the router.

### Early conclusion

- The current codebase already satisfies most of TASK 5.4’s goals.
- The main work is likely design/contract clarification, not large code changes.
- If implementation is needed, it will probably be limited to a small mapper/helper and possibly a dedicated read-model module for search reuse.
- Epic 4 and Epic 5 are now synchronized in the Jira plan as completed for the MVP scope.

## TASK 6.2 research notes

### Current code state

- `app/services/chat.py` currently implements only session lifecycle and user-message persistence; it does not orchestrate a response flow.
- `app/api/routers/chat.py` is still a thin CRUD-like router around session/message endpoints, with no AI orchestration path.
- `app/services/search.py` is the best retrieval source for listing context because it already centralizes tenant-scoped listing reads and query logging.
- `app/services/client.py` plus `app/repositories/client_repository.py` provide the client context pieces needed for chat: summary, preference_json, interaction_json, and recent listings.
- `app/models/chat.py` already has `summary_text` and `context_json`, which are enough for lightweight orchestration state.
- The repository currently has no `app/orchestrator/` package, so task 6.2 must introduce the minimal orchestration boundary.
- The architecture docs explicitly want router -> service -> orchestrator separation, with orchestration owning AI workflow decisions.
- The API inventory says chat session/message exists already, but response orchestration is still backlog; that matches task 6.2 exactly.

### Gaps to close for TASK 6.2

- Create a clear orchestrator contract for chat input, intermediate state, and output.
- Decide the minimal module layout for the new orchestration layer.
- Define how chat should load session history, client context, and search/listing context without putting that logic in the router.
- Decide where assistant response persistence and trace metadata should live.
- Confirm whether orchestration should return a draft response only or also persist the assistant message in the same flow.

### Recommended implementation direction

- Use LangGraph as the orchestration core instead of a hand-rolled pipeline so the LLM flow is explicit and extensible.
- Keep the router thin; it should only pass request data to the service.
- Make the service the owner of session access control, persistence, and LangGraph invocation.
- Keep retrieval helpers reusable by reading through `SearchService` and client context helpers instead of duplicating database access.
- Put prompt registry and memory summarization behind separate task boundaries so 6.2 stays focused.

### Early conclusion

- Task 6.2 is a real implementation gap, not just a documentation update.
- The main missing piece is an orchestration layer with a stable state contract.
- The codebase already has enough domain data to support it, so the work is mostly structural rather than schema-heavy.
- The final implementation should be LangGraph-based, matching the intended long-term LLM management direction.
