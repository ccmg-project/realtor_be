# Findings

## Current focus

TASK 5.3 is about logging search query and feedback for Epic 5, not changing the main search contract. The MVP goal is `search flow -> best-effort query log -> optional feedback log` with tenant-safe persistence.

## Search logging codebase review

### What already exists

- `app/models/search.py` already defines `SearchQuery` and `SearchFeedback` ORM models.
- `app/repositories/search_repository.py` already exposes `save_query(...)`, `list_by_broker(...)`, and `save_feedback(...)`.
- `app/services/search.py` already has best-effort query logging inside `_write_query_log(...)` when the payload is `SearchRequest`.
- `app/api/routers/search.py` already exposes a `/search/feedback` route, though it is currently thin and directly calls the repository through the service dependency.
- `app/schemas/search.py` already carries normalized filters, query text, and optional context fields that can be stored in logs.

### Current behavior observed

- Search query logging is best-effort and does not block the search response if persistence fails.
- The current query log stores normalized filters via `parsed_filters`, which aligns with the Epic 5 guidance better than storing raw keyword text alone.
- Feedback logging currently happens in the router flow rather than through a dedicated service method, so the separation of concerns is not fully clean yet.
- `list_by_broker(...)` already provides a minimal history query path for broker + tenant scoped search logs.

## Gap analysis for TASK 5.3

- The core persistence models and repository methods already exist, so the remaining work is mostly contract alignment and wiring.
- The biggest likely gap is a cleaner service-level API for feedback logging, so the router does not contain persistence logic directly.
- Another gap to verify is whether the current feedback payload should be expanded or constrained to the MVP event types described in the plan.
- It is still unclear whether query history needs a dedicated endpoint now or whether the repository method is enough for later UI/admin usage.

## Risks / open questions

- Whether feedback should be routed through `SearchService` or stay as a minimal endpoint wrapper.
- Whether the current route should validate `feedback_type` against a fixed enum of MVP values.
- Whether additional query history response shaping is needed for UI consumption.

## Implementation note for later

- Keep logging best-effort so search remains reliable even if persistence briefly fails.
- Keep tenant scoping in the search service/repository layer and avoid logging directly from UI-facing code where possible.
- Prefer storing structured normalized filter payloads in `parsed_filters`.
