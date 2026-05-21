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
- ORM Database Models đặt trong `app/models/`
- service injection qua dependencies hoặc factory

Không cố mô phỏng NestJS 100% bằng decorator tự chế nếu làm code khó đọc hơn.

### 1.2 Router mỏng, service rõ, orchestrator riêng

Phân chia trách nhiệm:

- **Router**: nhận request, validate, inject dependencies, trả response
- **Service**: xử lý use case nghiệp vụ của Realtor AI
- **Orchestrator**: xử lý workflow AI/LLM/RAG/chat reasoning
- **Repository**: truy cập database / vector store / external persistence
- **Security layer**: RBAC, tenant isolation, ownership checks (đặt trong `app/security/` và `app/policies/`)

### 1.3 Logic phải đúng chỗ

- Nếu là **luật nghiệp vụ bất động sản** → `service`
- Nếu là **quyết định AI: search / rewrite / generate / summarize** → `orchestrator`
- Nếu là **đọc/ghi DB** → `repository`
- Nếu là **quyền truy cập** → `dependencies` + `security`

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

## 3. Cấu trúc thư mục thực tế (Cập nhật sau Epic 7)

```text
project-root/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── dependencies/
│   │   │   ├── auth.py
│   │   │   ├── rbac.py
│   │   │   └── tenant.py
│   │   └── routers/
│   │       ├── auth.py
│   │       ├── chat.py
│   │       ├── client.py
│   │       ├── health.py
│   │       ├── listing.py
│   │       ├── role.py
│   │       └── search.py
│   ├── cli/
│   │   ├── import_crawl.py
│   │   └── db.py
│   ├── core/
│   │   ├── config.py
│   │   ├── exceptions.py
│   │   ├── lifespan.py
│   │   ├── logger.py
│   │   ├── openapi.py
│   │   └── responses.py
│   ├── database/
│   │   ├── base.py
│   │   ├── engine.py
│   │   ├── service.py
│   │   └── session.py
│   ├── infrastructure/
│   ├── models/
│   │   ├── analytics.py
│   │   ├── audit.py
│   │   ├── chat.py
│   │   ├── client.py
│   │   ├── listing.py
│   │   ├── search.py
│   │   └── user.py
│   ├── orchestrator/
│   │   ├── chat_graph.py
│   │   ├── chat_state.py
│   │   ├── context_manager.py
│   │   ├── embedding.py
│   │   ├── llm_orchestrator.py
│   │   ├── memory_summary.py
│   │   ├── prompt_manager.py
│   │   ├── retry_handler.py
│   │   ├── memory/
│   │   ├── nodes/
│   │   └── providers/
│   ├── policies/
│   │   └── access.py
│   ├── repositories/
│   │   ├── audit_repository.py
│   │   ├── chat_repository.py
│   │   ├── client_repository.py
│   │   ├── listing_repository.py
│   │   ├── search_repository.py
│   │   ├── session_repository.py
│   │   └── user_repository.py
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── chat.py
│   │   ├── client.py
│   │   ├── listing.py
│   │   ├── search.py
│   │   └── user.py
│   ├── security/
│   │   ├── auth.py
│   │   ├── guards.py
│   │   ├── rbac.py
│   │   ├── tenant.py
│   │   └── tokens.py
│   ├── seeds/
│   │   └── initial.py
│   ├── services/
│   │   ├── auth.py
│   │   ├── chat.py
│   │   ├── client.py
│   │   ├── listing.py
│   │   ├── search.py
│   │   └── mail.py
│   ├── test/
│   │   ├── test_auth_role_endpoints.py
│   │   ├── test_chat_router.py
│   │   └── ... (other tests)
│   └── utils/
├── docs/
│   ├── architecture/
│   ├── database/
│   ├── jira/
│   └── planning/
├── data/
├── docker-compose.yml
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

### Kiến trúc đề xuất & Thực tế

- `app/services/auth.py`
- `app/repositories/user_repository.py`
- `app/repositories/session_repository.py`
- `app/database/service.py`
- `app/security/rbac.py`
- `app/security/guards.py`
- `app/api/dependencies/`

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

### Kiến trúc đề xuất & Thực tế

- `app/services/listing.py`
- `app/repositories/listing_repository.py`
- `app/repositories/audit_repository.py`
- `app/cli/import_crawl.py` (Job/Import hiện tại)

### Logic

- CRUD listing
- import/export listing (qua CLI)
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

### Kiến trúc đề xuất & Thực tế

- `app/services/client.py`
- `app/repositories/client_repository.py`
- `app/repositories/chat_repository.py`
- `app/repositories/search_repository.py`
- `app/orchestrator/chat_graph.py`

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

### Kiến trúc đề xuất & Thực tế

- `app/services/chat.py`
- `app/repositories/chat_repository.py`
- `app/orchestrator/chat_graph.py`
- `app/orchestrator/memory_summary.py`
- `app/orchestrator/nodes/intent_classifier.py`
- `app/orchestrator/providers/`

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

### Kiến trúc đề xuất & Thực tế

- `app/services/search.py`
- `app/orchestrator/llm_orchestrator.py` (hoặc module xử lý nlp/embedding)
- `app/repositories/search_repository.py`
- `app/repositories/listing_repository.py`

### Logic

- parse natural language query thành structured filters
- kết hợp filter search + semantic search
- xếp hạng theo khớp nhu cầu, giá, vị trí, tiện ích, dự án
- lưu query để phân tích sau

---

## 4.6 Price intelligence (Tech Debt)

### Bảng liên quan

- `listings`
- `daily_stats`
- `search_queries`

### Tình trạng

- Chưa được implement đầy đủ trong MVP phase 1. Cần lên plan cho giai đoạn sau.

---

## 4.7 Dashboard / analytics (Tech Debt)

### Tình trạng

- Tạm thời mới có bảng schema và base repository, chưa có endpoint.

---

## 4.8 Import / Sync jobs

### Kiến trúc Thực tế

- Implement bằng các file script trong `app/cli/` (ví dụ `import_crawl.py`).
- Quản lý metadata bằng `cli.db`.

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
  -> orchestrator.run_search_graph() (nếu có parse query NLP)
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

- dependency factory trong `app/api/dependencies/`
- RBAC helpers trong `app/security/rbac.py`
- ownership checks trong `app/security/guards.py`
- database base/session/service trong `app/database/`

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

### Thực tế

- Prompt được quản lý thông qua `app/orchestrator/prompt_manager.py` và có version hoặc ID để tracing dễ dàng trong audit logs.

---

## 10. Graph organization strategy

### Thực trạng sau Epic 6 & 7

- Các graphs như `chat_graph.py` được để thẳng ở level `orchestrator/` để tránh phân mảnh thư mục quá mức cho MVP.
- Các nodes cụ thể được phân tách trong `app/orchestrator/nodes/`.
- Memory, Retry, Prompts, Provider abstraction được tách module riêng trong `orchestrator`.
- State type (`chat_state.py`) đặt cùng thư mục để dễ import.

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

## 12. Tech Debt & Missing Implementations (Phát hiện ở Epic 8)

Sau 2 tuần triển khai MVP, một số kiến trúc dự kiến ban đầu chưa được phát triển hoặc cần tối ưu:

- **Dashboard / Analytics**: Chưa có implementation rõ ràng, các service/repository cho `daily_stats` còn thiếu.
- **Price Intelligence**: Chưa có service hay graph chuyên dụng, cần xây dựng trong sprint sau.
- **Background Jobs**: Import/Sync job hiện tại chạy qua CLI, chưa có job queue chuẩn như Celery hay Redis Queue để tích hợp trực tiếp vào request lifecycle.
- **Infrastructure Abstractions**: Thư mục `infrastructure/` hiện đang trống, chưa tách biệt rõ ràng Redis Cache hay Vector Store ra khỏi logic orchestration/service.
- **Testing**: Thư mục `app/test/` đã có nhiều API tests, nhưng cần phủ sóng unit tests cho LLM nodes và orchestrator kĩ hơn.

---

## 13. Tổng kết

Kiến trúc đúng cho Realtor AI Copilot MVP nên là:

- **FastAPI native style** cho router và dependency
- **Service layer** cho nghiệp vụ sản phẩm
- **Orchestrator** cho AI workflow
- **Repository** cho persistence
- **Security layer** cho RBAC và tenant isolation

Cách này giúp code:

- dễ hiểu,
- dễ test,
- dễ mở rộng,
- phù hợp với schema database hiện tại,
- và bám sát toàn bộ phạm vi MVP đã mô tả trong tài liệu sản phẩm.
