# Quick guide for starting a task in `docs/jira/`

Use this file as the minimum reading list before starting any Jira task.

## Read only these first

1. `docs/jira/realtor_ai_2_week_jira_plan.md`
   - Tells you which epic/task you are working on.

2. `docs/jira/realtor_ai_epic2_detailed_plan.md`
   - Read this only if the task is about auth, RBAC/PBAC, or tenant isolation.

3. `docs/plan/task_plan.md`
   - Shows the current project phases and what is already done.

4. `docs/plan/findings.md`
   - Contains the latest research notes, risks, and decisions.

5. `docs/database/schema.sql`
   - Source of truth for tables, relations, and fields.

6. `docs/plan/api_inventory.md`
   - Quick module/API map for implementation work.

## Read project structure only when needed

If you need to understand how the backend is wired, read:
- `docs/architecture/fastapi_llm_project_structure_plan.md`
- `app/main.py`
- `app/api/api.py`
- `app/core/config.py`
- `app/core/security.py`
- `app/core/database.py`
- `app/models/__init__.py`

## Read domain files only for the task you touch

- Auth / password reset → `app/api/routers/auth.py`, `app/api/dependencies/auth.py`, `app/services/auth.py`, `app/schemas/auth.py`, `app/schemas/password_reset.py`
- RBAC / PBAC → `app/models/policy.py`, `app/models/user.py`, `app/repositories/permission_repository.py`, `app/api/dependencies/permissions.py`
- Tenant isolation → `app/api/dependencies/tenant.py`, `app/models/user.py`
- Listings → `app/models/listing.py`, `app/repositories/listing_repository.py`
- Clients / CRM → `app/models/client.py`, `app/repositories/client_repository.py`
- Search → `app/models/search.py`, `app/repositories/search_repository.py`
- Chat / memory → `app/models/chat.py`, `app/repositories/chat_repository.py`
- Audit / analytics / jobs → `app/models/audit.py`, `app/models/analytics.py`, `app/repositories/audit_repository.py`, `app/repositories/analytics_repository.py`

## Rule of thumb

When I ask you to do a task in `@docs/jira/`, read only the files above that match the task, then start working.

That is enough context to understand the project and begin implementation.

## Current project status

- Epic 3 listings domain is complete for MVP, including repository/service, CRUD API, import skeleton, and audit trail.
- Prefer treating Epic 3 as done unless a new Jira task explicitly reopens a listing sub-scope.
- For new listing work, consult `docs/jira/realtor_ai_epic3_detailed_plan.md` and the latest `docs/plan/task_plan.md` / `docs/plan/findings.md` before changing code.
- Epic 5 (Search & Retrieval flow) is complete for MVP, including database-level search service, search query and feedback logs, and structured search filters.
- Epic 6 (Chat Orchestration, Memory & Prompt Registry) is complete for MVP, featuring a LangGraph-based orchestrator, Mem0 service (Qdrant storage integration), PromptManager with version control, chat CRUD APIs, and telemetry/latency audit logs.
