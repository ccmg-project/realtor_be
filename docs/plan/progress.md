# Progress log

## 2026-05-17
- Updated planning docs to reflect that Epic 3 is complete for MVP.
- Marked listing repository/service, CRUD APIs, import skeleton, and audit trail as done in `docs/plan/task_plan.md`.
- Added a clear note in `docs/plan/docs_guide.md` that Epic 3 should be treated as finished unless a new Jira task reopens listing scope.
- Captured follow-up notes for super admin tenant scope and future audit query endpoints.
- Started TASK 4.3 planning by reviewing `app/models/client.py`, `app/repositories/client_repository.py`, `app/services/client.py`, `app/repositories/audit_repository.py`, and `app/api/routers/client.py`.
- Noted that `interaction_json` exists already, but client-specific note/timeline endpoints and history retrieval are still missing.
- Chose an MVP direction: append-only interaction timeline stored in `clients.interaction_json.events`, with `summary` as a readable rollup and `audit_logs`/`activity_logs` kept separate.
- Found a likely bug in `AuditDatabaseService.log_activity(...)`: it writes `meta_json`, while schema/model expect `metadata` / `meta_data`.
- Added router tests for `POST /clients/{client_id}/interactions` and `GET /clients/{client_id}/timeline` in `app/test/test_client_router.py`.
- Verified the new test file with `python -m pytest -q app/test/test_client_router.py -q`.
- Updated `app/seeds/initial.py` so the demo tenant now includes seeded client interaction timeline events and a matching sample activity log for easier manual testing.
- Implemented initial client interaction timeline support:
  - added `ClientInteractionCreate`, `ClientInteractionEvent`, and `ClientTimelineResponse`
  - added `ClientDatabaseService.append_interaction(...)` and `get_interaction_events(...)`
  - added `ClientService.append_interaction(...)` and `get_timeline(...)`
  - exposed `POST /clients/{client_id}/interactions` and `GET /clients/{client_id}/timeline`
  - fixed `AuditDatabaseService.log_activity(...)` to write `meta_data`
- Verified changed Python files compile with `py_compile`.

## 2026-05-21
- Completed Epic 5 (Search & Retrieval flow) implementation:
  - Designed and implemented `SearchFilters` and `SearchRequest`/`SearchResult` schemas in `app/schemas/search.py`.
  - Built `SearchService` in `app/services/search.py` to coordinate query parsing, `ListingDatabaseService` query execution, tenant scoping, and best-effort `SearchQuery`/`SearchFeedback` log ingestion.
  - Exposed structured search routes `/search` and `/search/feedback` under `/api/v1/search`.
  - Configured test router suites verifying secure cross-tenant listing isolation and search results persistence.
- Completed Epic 6 (Chat Orchestrator, Mem0 integration, PromptManager registry, telemetry) implementation:
  - Constructed a LangGraph orchestrator graph (`build_chat_graph`) in `app/orchestrator/chat_graph.py` with intent classification and modular routing nodes (`load_session`, `classify_intent`, context assemblers, `llm_greeting`, `llm_with_context`, and `build_trace`).
  - Integrated `Mem0Service` in `app/orchestrator/memory/mem0_service.py` leveraging Qdrant vector database for long-term semantic memory storage under a tenant/session scope.
  - Designed and implemented `PromptManager` in `app/orchestrator/prompt_manager.py` with localized YAML files supporting structured system instruction rendering, version history, and hot-swapping prompt configs.
  - Built `ChatDatabaseService` and exposed chat routing APIs under `/api/v1/chat` including session list/retrieve/create, messages append/history, and memory CRUD (`GET /chat/sessions/{session_id}/memories`, `POST /chat/sessions/{session_id}/memories/refresh`, etc.).
  - Configured rolling session summary updates triggered at `SUMMARY_TURN_LIMIT = 5` and telemetry tracing (latency, prompt version, input/output tokens, and model details) embedded in `ChatMessage.meta_data`.
  - Fully updated all documentation files (`docs/Realtor_AI_HLR_MVP.md`, `docs/api/test_chat_api_guide.md`, `docs/plan/api_inventory.md`, `docs/plan/task_plan.md`, `docs/plan/docs_guide.md`, `docs/jira/realtor_ai_epic5_detailed_plan.md`) to represent the exact implementation specifications.

