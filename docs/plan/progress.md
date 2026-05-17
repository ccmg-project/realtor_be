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
