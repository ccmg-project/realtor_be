# FastAPI + LLM Project Structure Plan for Realtor AI Copilot

## 0. Mục tiêu của tài liệu

Tài liệu này mô tả cấu trúc dự án FastAPI cho **Realtor AI Copilot MVP**, bám sát:

- `docs/Realtor_AI_HLR_MVP.md`
- `docs/database/schema.sql`
- nguyên tắc **FastAPI native style + dependency injection**

Mục tiêu là tạo một kiến trúc:

- sạch,
- dễ maintain,
- dễ test,
- có RBAC rõ ràng, tenant isolation và ownership checks,
- tách bạch business logic khỏi AI orchestration,
- đủ nhỏ cho MVP nhưng không khóa chặt khả năng mở rộng.

---

## 1. Nguyên tắc kiến trúc

### 1.1 FastAPI native style là mặc định

FastAPI nên được dùng theo đúng thế mạnh của nó:

- `APIRouter` cho endpoint grouping
- `Depends(...)` cho auth, tenant, permission, pagination, locale, request-scoped context
- `Security(...)` khi cần security scheme rõ ràng trong OpenAPI
- Pydantic `BaseModel` schemas cho request/response validation
- Schema application layer nên đặt trong `app/schemas/` để tách khỏi database schema và làm DTO layer rõ ràng hơn
- service injection qua dependencies hoặc factory

Không cố mô phỏng NestJS 100% bằng decorator tự chế nếu làm code khó đọc hơn.

### 1.2 Router mỏng, service rõ, orchestrator riêng

Phân chia trách nhiệm:

- **Router**: nhận request, validate, inject dependencies, trả response
- **Service**: xử lý use case nghiệp vụ của Realtor AI
- **Orchestrator**: xử lý workflow AI/LLM/RAG/chat reasoning
- **Repository**: truy cập database / vector store / external persistence
- **Policy layer**: RBAC, tenant isolation, ownership checks

### 1.3 Logic phải đúng chỗ

- Nếu là **luật nghiệp vụ bất động sản** → `service`
- Nếu là **quyết định AI: search / rewrite / generate / summarize** → `orchestrator`
- Nếu là **đọc/ghi DB** → `repository`
- Nếu là **quyền truy cập** → `dependencies` + `policies`

### 1.4 MVP-first

Thiết kế phải bám sát MVP hiện tại:

- AI Search
- CRM khách hàng
- Listing management
- Broker management
- Conversation/chat có ngữ cảnh
- Price intelligence
- Realtime chat cơ bản
- Admin dashboard
- Import/sync pipeline

### 1.5 Database-driven domain

`docs/database/schema.sql` là nguồn chuẩn cho domain model MVP, còn tầng truy cập DB được gom trong `app/database/`:

- multi-tenant
- RBAC
- users / sessions
- listings
- clients
- chat sessions / messages
- search tracking
- audit logs
- jobs / stats

---

## 2. Bức tranh tổng thể của request flow

### Flow chuẩn khi gọi một endpoint

```text
Client
  -> FastAPI Router
  -> Dependencies (auth / tenant / role / permission)
  -> Service (use case)
  -> Repository / Database service / Infrastructure
  -> Orchestrator (nếu có AI/RAG/chat)
  -> Service (post-process, persist)
  -> Router
  -> Response
```

### Quy tắc thực tế

- Router không chứa business logic.
- Service không tự build graph chi tiết.
- Orchestrator không tự quyết quyền truy cập dữ liệu.
- Repository không biết gì về LLM logic.

---

## 3. Cấu trúc thư mục đề xuất

```text
project-root/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── deps.py
│   │   ├── routers/
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── listings.py
│   │   ├── clients.py
│   │   ├── chat.py
│   │   ├── search.py
│   │   ├── dashboard.py
│   │   ├── import_jobs.py
│   │   ├── sync_jobs.py
│   │   └── health.py
│   │       └── __init__.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   ├── exceptions.py
│   │   ├── lifespan.py
│   │   └── constants.py
│   ├── database/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── engine.py
│   │   ├── session.py
│   │   └── service.py
│   ├── policies/
│   │   ├── auth.py
│   │   ├── guards.py
│   │   └── rbac.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── listing_service.py
│   │   ├── client_service.py
│   │   ├── chat_service.py
│   │   ├── search_service.py
│   │   ├── dashboard_service.py
│   │   ├── import_service.py
│   │   ├── sync_service.py
│   │   ├── price_insight_service.py
│   │   └── health_service.py
│   ├── orchestrator/
│   │   ├── graphs/
│   │   │   ├── chat_graph.py
│   │   │   ├── search_graph.py
│   │   │   ├── listing_recommendation_graph.py
│   │   │   └── memory_graph.py
│   │   ├── nodes/
│   │   │   ├── classify_intent.py
│   │   │   ├── parse_filters.py
│   │   │   ├── retrieve_listings.py
│   │   │   ├── rerank_results.py
│   │   │   ├── summarize_memory.py
│   │   │   ├── generate_answer.py
│   │   │   └── extract_facts.py
│   │   ├── state/
│   │   │   ├── chat_state.py
│   │   │   ├── search_state.py
│   │   │   └── recommendation_state.py
│   │   ├── prompts/
│   │   │   ├── v1/
│   │   │   ├── v2/
│   │   │   └── registry.py
│   │   ├── providers/
│   │   │   ├── openai_provider.py
│   │   │   ├── gemini_provider.py
│   │   │   └── local_provider.py
│   │   ├── memory/
│   │   │   ├── memory_store.py
│   │   │   └── memory_adapter.py
│   │   └── __init__.py
│   ├── repositories/
│   │   ├── base_repository.py
│   │   ├── user_repository.py
│   │   ├── session_repository.py
│   │   ├── listing_repository.py
│   │   ├── client_repository.py
│   │   ├── chat_repository.py
│   │   ├── search_repository.py
│   │   ├── audit_log_repository.py
│   │   ├── import_job_repository.py
│   │   ├── sync_job_repository.py
│   │   └── stats_repository.py
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── listing.py
│   │   ├── client.py
│   │   ├── chat.py
│   │   ├── search.py
│   │   ├── dashboard.py
│   │   ├── job.py
│   │   └── common.py
│   │   # Application schema layer for FastAPI request/response models
│   ├── infrastructure/
│   │   ├── db/
│   │   │   ├── postgres.py
│   │   │   ├── mongo.py
│   │   │   └── migrations/
│   │   ├── vectorstore/
│   │   │   ├── qdrant.py
│   │   │   └── search_index.py
│   │   ├── cache/
│   │   │   └── redis.py
│   │   ├── llm/
│   │   │   ├── client_factory.py
│   │   │   └── provider_registry.py
│   │   ├── storage/
│   │   │   └── file_storage.py
│   │   └── observability/
│   │       ├── audit.py
│   │       ├── metrics.py
│   │       └── tracing.py
│   ├── utils/
│   │   ├── pagination.py
│   │   ├── time.py
│   │   ├── ids.py
│   │   └── parsing.py
│   └── dependencies.py
├── tests/
├── docs/
│   ├── architecture/
│   ├── database/
│   └── planning/
├── data/
├── scripts/
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── README.md
```

---

## 4. Mapping MVP modules to code layers

## 4.1 Auth / RBAC / tenant isolation

### Bảng liên quan

- `users`
- `roles`
- `permissions`
- `role_permissions`
- `policies`
- `user_sessions`
- `tenants`

### Kiến trúc đề xuất

- `services/auth_service.py`
- `repositories/user_repository.py`
- `repositories/session_repository.py`
- `database/service.py`
- `security/rbac.py`
- `security/guards.py`
- `api/deps.py`

### Logic

- xác thực user bằng JWT + refresh token
- inject `current_user` bằng dependency
- inject `current_tenant`
- check role bằng dependency factory
- check permission bằng RBAC helper
- check ownership/tenant isolation ở service hoặc RBAC guard layer

---

## 4.2 Listing management

### Bảng liên quan

- `listings`
- `audit_logs`
- `import_jobs`
- `sync_jobs` nếu có ở schema mở rộng

### Kiến trúc đề xuất

- `services/listing_service.py`
- `repositories/listing_repository.py`
- `repositories/audit_log_repository.py`
- `services/import_service.py`
- `services/sync_service.py`
- `orchestrator/graphs/listing_recommendation_graph.py`

### Logic

- CRUD listing
- import/export listing
- attach media, tags, attributes, geo
- trạng thái draft/active/inactive/sold/rented
- indexing để phục vụ search

---

## 4.3 CRM / Client management

### Bảng liên quan

- `clients`
- `client_listings`
- `chat_sessions`
- `chat_messages`
- `search_queries`

### Kiến trúc đề xuất

- `services/client_service.py`
- `repositories/client_repository.py`
- `repositories/chat_repository.py`
- `repositories/search_repository.py`
- `orchestrator/graphs/chat_graph.py`

### Logic

- tạo/sửa/xoá khách hàng
- quản lý nhu cầu, budget, preference, interaction history
- lưu listing đã gửi cho khách
- gắn chat session với client

---

## 4.4 Chat / Conversation có ngữ cảnh

### Bảng liên quan

- `chat_sessions`
- `chat_messages`
- `search_queries`
- `user_sessions`

### Kiến trúc đề xuất

- `services/chat_service.py`
- `repositories/chat_repository.py`
- `orchestrator/graphs/chat_graph.py`
- `orchestrator/nodes/summarize_memory.py`
- `orchestrator/nodes/classify_intent.py`
- `orchestrator/nodes/generate_answer.py`

### Logic

- lưu message ngay khi user gửi
- lấy session history gần nhất
- summarize theo chu kỳ 10 lượt hoặc ngưỡng token
- giữ summary ngắn + vài messages gần nhất
- dùng memory store nếu cần long-term preference

### Quan trọng

`chat_service` sở hữu business flow của session và persistence. `orchestrator` chỉ quyết định cách AI trả lời dựa trên context đã được service cấp.

---

## 4.5 AI Search

### Bảng liên quan

- `search_queries`
- `search_feedback`
- `listings`
- `clients`
- `chat_sessions`

### Kiến trúc đề xuất

- `services/search_service.py`
- `orchestrator/graphs/search_graph.py`
- `orchestrator/nodes/parse_filters.py`
- `orchestrator/nodes/retrieve_listings.py`
- `orchestrator/nodes/rerank_results.py`
- `repositories/search_repository.py`
- `repositories/listing_repository.py`

### Logic

- parse natural language query thành structured filters
- kết hợp filter search + semantic search
- xếp hạng theo khớp nhu cầu, giá, vị trí, tiện ích, dự án
- lưu query để phân tích sau

---

## 4.6 Price intelligence

### Bảng liên quan

- `listings`
- `daily_stats`
- `search_queries`

### Kiến trúc đề xuất

- `services/price_insight_service.py`
- `repositories/stats_repository.py`
- `repositories/listing_repository.py`

### Logic

- tính median/average theo khu vực, loại BĐS, diện tích
- sinh insight: rẻ / hợp lý / cao hơn mặt bằng
- phục vụ broker ra quyết định

---

## 4.7 Dashboard / analytics

### Bảng liên quan

- `daily_stats`
- `audit_logs`
- `search_queries`
- `listings`
- `clients`

### Kiến trúc đề xuất

- `services/dashboard_service.py`
- `repositories/stats_repository.py`
- `repositories/audit_log_repository.py`

### Logic

- tổng hợp search count
- listing active count
- active users
- conversion / interaction metrics
- truy vấn nhanh cho admin dashboard

---

## 4.8 Import / Sync jobs

### Bảng liên quan

- `import_jobs`
- `sync_jobs`
- `listings`

### Kiến trúc đề xuất

- `services/import_service.py`
- `services/sync_service.py`
- `repositories/import_job_repository.py`
- `repositories/sync_job_repository.py`

### Logic

- import listing từ file/nguồn ngoài
- tracking trạng thái job
- log error / success rows
- đồng bộ nguồn dữ liệu ngoài vào DB/search index

---

## 5. Luồng xử lý chuẩn cho `/chat`

### 5.1 Flow tổng quát

```text
POST /api/v1/chat
  -> auth dependency
  -> tenant dependency
  -> permission / ownership checks
  -> chat_service.create_or_resume_session()
  -> chat_service.save_user_message()
  -> chat_service.build_context()
  -> orchestrator.run_chat_graph()
  -> chat_service.save_assistant_message()
  -> chat_service.save_search_query_if_any()
  -> response
```

### 5.2 Phân công trách nhiệm

#### Router

- nhận request
- validate payload
- inject dependencies
- gọi service

#### Service

- kiểm tra session thuộc tenant/user nào
- tải client/listing context liên quan
- lưu message
- gọi orchestrator
- lưu kết quả

#### Orchestrator

- classify intent
- decide search vs no-search
- parse filters nếu cần
- retrieve relevant listings or facts
- summarize memory
- generate answer

#### Repository

- query chat history
- persist messages
- fetch client/listing/search context

### 5.3 Kết luận cho `/chat`

`orchestrator` xử lý **AI workflow logic**. `service` xử lý **business logic + persistence + access control orchestration**.

---

## 6. Luồng xử lý chuẩn cho `/search`

```text
POST /api/v1/search
  -> auth + tenant + permission
  -> search_service.search()
  -> orchestrator.run_search_graph()
  -> listing_repository query + rerank
  -> save search query
  -> return ranked results
```

### Điểm cần lưu ý

- nếu search phục vụ broker, service phải biết context broker và tenant
- orchestrator chỉ nên nhận input đã được chuẩn hóa
- query raw nên được lưu vào `search_queries`

---

## 7. RBAC theo FastAPI native style

### 7.1 Các dependency nên có

- `get_current_user`
- `get_current_tenant`
- `require_roles([...])`
- `require_permissions([...])`
- `require_ownership(resource_type)` nếu cần
- `require_tenant_access()`

### 7.2 Ví dụ sử dụng

- `POST /listings` → `require_permissions(["listing:create"])`
- `DELETE /clients/{id}` → `require_permissions(["client:delete"])`
- `GET /dashboard` → `require_roles(["admin"])`

### 7.3 Cách tổ chức code

- dependency factory trong `api/deps.py`
- RBAC helpers trong `security/rbac.py`
- ownership checks trong `security/guards.py`
- database base/session/service trong `database/`

---

## 8. Mapping database schema sang domain layer

### 8.1 Identity / access

- `tenants` → tenant domain
- `users` → user account + broker profile
- `roles`, `permissions`, `role_permissions`, `policies` → authorization domain
- `user_sessions` → session/revocation domain

### 8.2 Realtor operations

- `listings` → inventory/listing domain
- `clients` → CRM domain
- `client_listings` → recommendation / outreach domain
- `chat_sessions`, `chat_messages` → conversation domain
- `search_queries`, `search_feedback` → search analytics domain
- `audit_logs` → audit domain
- `import_jobs` → ingestion/jobs domain
- `daily_stats` → analytics domain

### 8.3 Kết luận

Schema hiện tại đã đủ để triển khai MVP nếu kiến trúc code bám đúng domain ở trên.

---

## 9. Prompt versioning strategy

### Nguyên tắc

- prompt là asset có version
- không hardcode prompt trong service
- mỗi thay đổi prompt phải trace được

### Tổ chức đề xuất

```text
app/orchestrator/prompts/
├── v1/
│   ├── chat_system.jinja2
│   ├── search_system.jinja2
│   ├── summarize_memory.jinja2
│   └── recommendation.jinja2
├── v2/
└── registry.py
```

### PromptManager

- load theo version
- fallback version an toàn
- inject variables từ context
- log prompt version vào audit / telemetry

---

## 10. Graph organization strategy

### 10.1 `graphs/`

Chỉ mô tả workflow.

### 10.2 `nodes/`

Mỗi node nên nhỏ, test được, ít side effects.

### 10.3 `state/`

Typed state cho từng workflow:

- chat state
- search state
- recommendation state

### 10.4 Mục tiêu cho MVP

- chat graph
- search graph
- memory graph
- recommendation graph

---

## 11. Deployment / runtime

### Local development

- FastAPI app chạy bằng Uvicorn
- UI nếu có chạy tách riêng
- Postgres và các infra service qua Docker Compose

### Production-ready direction

- env-based config
- healthcheck endpoint
- structured logging
- background jobs cho import/sync
- vector search và DB tách rõ

---

## 12. MVP implementation order

### Phase 1 — Foundation

- config
- logging
- database connections
- auth + RBAC + tenant
- healthcheck

### Phase 2 — Core Realtor modules

- listings CRUD
- clients CRUD
- chat sessions/messages
- search queries

### Phase 3 — AI layer

- orchestrator graphs
- search graph
- chat graph
- prompt registry
- LLM provider abstraction

### Phase 4 — Intelligence & analytics

- price insight
- dashboard metrics
- search feedback
- audit logs

### Phase 5 — Jobs & sync

- import jobs
- sync jobs
- file ingestion pipelines

---

## 13. Tổng kết

Kiến trúc đúng cho Realtor AI Copilot MVP nên là:

- **FastAPI native style** cho router và dependency
- **Service layer** cho nghiệp vụ sản phẩm
- **Orchestrator** cho AI workflow
- **Repository** cho persistence
- **Policy layer** cho RBAC và tenant isolation

Cách này giúp code:

- dễ hiểu,
- dễ test,
- dễ mở rộng,
- phù hợp với schema database hiện tại,
- và bám sát toàn bộ phạm vi MVP đã mô tả trong tài liệu sản phẩm.
