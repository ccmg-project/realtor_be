# Kế hoạch làm việc

## Mục tiêu

Rút gọn HLR của dự án Realtor AI Copilot thành bản MVP clean hơn, sau đó cập nhật thiết kế database và cấu trúc dự án FastAPI theo hướng thực thi thực tế.

## Phạm vi

- Giữ đủ chức năng chính của hệ thống
- Thêm ý tưởng triển khai cho từng chức năng
- Cập nhật thiết kế dữ liệu theo hướng **RBAC-only** cho MVP
- Bổ sung cấu trúc dự án FastAPI + LLM bám sát database/schema hiện có
- Ưu tiên hướng đi thực tế, tránh over-engineering

## Phases

### Phase 1 - Chuẩn hóa tài liệu MVP

- Rút gọn HLR hiện tại
- Viết lại theo cấu trúc dễ đọc, tập trung MVP
- Ghi rõ ý tưởng triển khai cho từng chức năng

### Phase 2 - Thiết kế database và ERD

- Xác định entities chính
- Mô tả quan hệ giữa các bảng
- Chuẩn bị sơ đồ ERD dạng Mermaid
- Chốt lại hướng authorization là RBAC-only, giữ tenant isolation và ownership guard cho MVP

### Phase 3 - Thiết kế diagram phân tích

- Use Case Diagram tổng quan
- Use Case Diagram chi tiết theo module
- Class Diagram
- Sequence Diagram
- Activity Diagram

#### Phase 3A - Plan use case diagram theo module

- Search module
- CRM / Customer module
- Listing module
- Chat / Memory module
- Admin / Permission module

### Cập nhật phạm vi MVP mới

- MVP hiện tại theo hướng một tenant vận hành chính, nhưng schema vẫn giữ `tenant_id` để sẵn sàng mở rộng
- Loại khỏi phạm vi MVP: Booking và mô hình PBAC phức tạp
- Authorization cho MVP dùng RBAC + tenant isolation + ownership guard

#### Quy tắc cho từng use case diagram

- Mỗi module phải có 1 use case diagram riêng nếu số chức năng đủ lớn
- Phải chỉ rõ actor chính của module
- Phải chỉ rõ use case bắt buộc bằng `<<include>>`
- Phải chỉ rõ use case mở rộng bằng `<<extend>>`
- Không trộn quá nhiều module vào một sơ đồ nếu làm sơ đồ khó đọc

#### Mục tiêu đầu ra của Phase 3A

- Danh sách use case chi tiết cho từng module
- Danh sách include/extend tương ứng
- Thứ tự ưu tiên vẽ theo mức độ quan trọng MVP

### Phase 4 - Hoàn thiện bộ tài liệu khởi đầu dự án

- Tổng hợp thành một bản dễ dùng cho coding
- Đảm bảo có thể làm nền cho backend/frontend/database

### Phase 5 - Cập nhật cấu trúc dự án FastAPI + LLM

- Chuẩn hóa lại skeleton dự án theo FastAPI native style + dependency injection
- Tách rõ `api/`, `services/`, `orchestrator/`, `repositories/`, `policies/`, `infrastructure/`
- Bám sát phạm vi MVP Realtor AI và schema database hiện có
- Làm rõ flow `/chat`, `/search`, `/clients`, `/listings` để phục vụ triển khai thực tế
- Điều chỉnh tài liệu để thể hiện rõ **RBAC-only** thay vì PBAC

#### Mục tiêu đầu ra của Phase 5

- Có một tài liệu cấu trúc dự án đủ rõ để bắt đầu code
- Service layer được mô tả riêng, không bị trộn với orchestrator
- Kiến trúc thể hiện đầy đủ auth, RBAC, tenant isolation, audit, jobs và analytics

## Nguyên tắc

- Không đưa chi tiết kỹ thuật quá sớm nếu chưa cần cho MVP
- Luôn tách rõ chức năng nào thuộc MVP, chức năng nào để sau
- Mọi bổ sung diagram phải phục vụ trực tiếp cho việc triển khai

### Phase 6 - Refactor cấu trúc code & bootstrap ORM models

#### Mục tiêu

- Tách `repositories/models.py` thành `app/models/` theo từng domain
- Gộp `api/docs/` vào `core/openapi.py`
- Thêm đủ ORM models cho toàn bộ schema MVP
- Fix bảo mật `jwt_secret_key`

#### Kết quả

- Tạo `app/models/` với 8 file domain: `user`, `policy`, `listing`, `client`, `chat`, `search`, `audit`, `analytics`
- Toàn bộ 19 bảng trong `schema.sql` đã có ORM model tương ứng
- `api/docs/common.py` và `api/docs/security.py` đã được merge vào `core/openapi.py` và xóa
- `repositories/models.py` đã được xóa, imports toàn bộ chuyển sang `app/models.*`
- `jwt_secret_key` không còn hardcode default, bắt buộc từ `.env`

#### Trạng thái: **hoàn tất**

### Phase 8 - Nghiên cứu và triển khai TASK 2.2 RBAC

#### Mục tiêu

- Đọc toàn bộ tài liệu liên quan để chốt phạm vi TASK 2.2
- Rà soát `app/` để tìm điểm chèn role/permission/tenant guard
- Xác định phần nào đã có, phần nào còn thiếu trước khi implement

#### Kết quả mong đợi

- Bản research đủ dùng để bắt đầu code TASK 2.2
- Danh sách file liên quan tới auth/RBAC/tenant được map rõ
- Ghi chú rủi ro và điểm cần quyết định trước khi sửa code

#### Trạng thái: **hoàn tất**

### Phase 7 - Tách nhỏ DatabaseService theo domain

#### Mục tiêu

- Tách `app/repositories/database_service.py` (monolithic DAO) thành nhiều class nhỏ.
- Vẫn giữ nguyên pattern DatabaseService (DAO) nhưng phân tách ranh giới rõ ràng.
- Chỉnh sửa `deps.py` và các file service để dùng dependencies mới.

#### Kết quả

- Tạo `app/repositories/__init__.py` và 8 files repository: `user_repository.py`, `session_repository.py`, `permission_repository.py`, `listing_repository.py`, `client_repository.py`, `chat_repository.py`, `search_repository.py`, `audit_repository.py`, `analytics_repository.py`.
- Tách AuthService để nhận 2 injected DAO: `UserDatabaseService` và `SessionDatabaseService`.
- Sửa `auth.py` router để truyền đúng dependency.
- Đã xóa file cũ `app/repositories/database_service.py`.

#### Trạng thái: **hoàn tất**

---

## Trạng thái

- Phase 1: hoàn tất
- Phase 2: hoàn tất (schema MVP đã có)
- Phase 3: hoàn tất (đã có Use Case và Activity diagram chi tiết)
- Phase 4 (Epic 4 - CRM Client): hoàn tất
- Phase 5: hoàn tất (kiến trúc FastAPI + plan cấu trúc thư mục)
- Phase 6: hoàn tất (refactor models, openapi, xóa file cũ, fix jwt)
- Phase 7: hoàn tất (tách nhỏ DatabaseService theo domain)
- Phase 8: hoàn tất (research auth/RBAC/tenant cho TASK 2.2)
- Phase 9 (Epic 5 - Search & Retrieval): hoàn tất
- Phase 10 (Epic 6 - Chat & Memory): hoàn tất
- Phase 11 (Epic 8 - Release Readiness): hoàn tất (Đồng bộ tài liệu kiến trúc với codebase)

## Bổ sung sau yêu cầu mới

### Rà soát TASK 2.1 theo Epic 2

- TASK 2.1 login/auth core: đã triển khai trong code hiện tại
- TASK 2.1A forgot password: đã triển khai endpoint + reset token + email flow
- TASK 2.1B reset password: đã triển khai endpoint + đổi mật khẩu + revoke session
- Cần xác nhận lại `reset_password_base_url` là biến môi trường chính thức hay hardcode tạm cho FE dev
- Nếu schema DB chưa có bảng `password_reset_tokens`, cần bổ sung migration/model đồng bộ trước khi coi xong phần này

### Phase 3B - Inventory chức năng và API theo module

- Đọc lại toàn bộ tài liệu `docs/` và `docs/Realtor_AI_HLR_MVP.md`
- Thống kê đầy đủ module, chức năng, API dự kiến
- Ghi rõ chức năng nào thuộc MVP, chức năng nào để sau
- Tạo file inventory để dùng trực tiếp khi code
- Cập nhật tiến trình vào `docs/plan/progress.md`

### Trạng thái Phase 3B

- Đã hoàn tất bản inventory đầu tiên tại `docs/plan/api_inventory.md`
- Cần review lại nếu sau này có thay đổi phạm vi MVP hoặc tách controller/service chi tiết hơn

## Ghi chú

Bản làm việc hiện tại đang nằm trong `docs/` để dễ tiếp tục và tái sử dụng giữa các session.

## Cập nhật mới - Phần chat có ngữ cảnh (Mem0 + LangGraph)

### Mục tiêu bổ sung

- Tích hợp kiến thức đã nghiên cứu về Mem0 vào phần chat có ngữ cảnh của MVP
- Mô tả rõ cách summary hội thoại, memory dài hạn và cập nhật bộ nhớ hoạt động cùng nhau
- Giữ thiết kế đơn giản, không tách quá nhiều lớp không cần thiết

### Phạm vi cập nhật

- `docs/Realtor_AI_HLR_MVP.md` tại phần 4.5 Conversation / Chat có ngữ cảnh
- Ghi chú cách summary theo cụm khoảng 10 lượt chat rồi reset bộ đếm
- Ghi chú cách Mem0/LangGraph xử lý memory dài hạn tách khỏi summary

### Trạng thái mới

- Chat có ngữ cảnh: đang chuẩn bị cập nhật
- Cần phản ánh rõ trong tài liệu MVP trước khi sang bước database/ERD nếu phần chat ảnh hưởng schema

## Cập nhật mới - Activity Diagram theo module chính

### Mục tiêu bổ sung

- Bổ sung activity diagram chi tiết cho các flow MVP quan trọng để làm tài liệu bám flow code.
- Dùng chung style với `docs/diagram/activity_diagram/demo2.drawio` để giữ tính nhất quán.

### Phạm vi cập nhật

- Duy trì `search_activity.drawio` cho luồng tìm kiếm.
- Thêm các flow còn thiếu trong `docs/diagram/activity_diagram/`:
  - `crm_client_activity.drawio`
  - `listing_share_activity.drawio`
  - `booking_activity.drawio`
  - `chat_context_activity.drawio`
  - `tenant_user_admin_activity.drawio`

### Trạng thái mới

- Bộ activity diagram chính của MVP: đã có bản v1 đủ chi tiết để đọc flow nghiệp vụ và định hướng code.

## TASK 4 - Clients / CRM Epic 4

### TASK 4.3 — Bổ sung activity log và interaction JSON cho clients

### Trạng thái

- TASK 4.3: đã chốt hướng design mức MVP

### Ghi chú làm việc ban đầu

- `interaction_json` đã có sẵn trong ORM client, nên ưu tiên mở rộng service/schema hơn là thêm bảng mới.
- `audit_logs` / `activity_logs` đã có infrastructure nền, nhưng chưa có flow client-specific cho notes/timeline.
- Cần xác định rõ MVP sẽ dùng note lưu trong JSON hay thêm endpoint timeline riêng trước khi code.

### Chốt design MVP

- Lưu interaction theo kiểu append-only trong `clients.interaction_json.events`.
- Giữ `summary` làm bản tóm tắt đọc nhanh, không thay thế timeline.
- Structural audit (`audit_logs`) và activity log (`activity_logs`) là hai lớp khác nhau: một cho mutation, một cho activity feed.
- Nếu UI cần lịch sử riêng, ưu tiên endpoint `GET /clients/{client_id}/activities`; nếu chưa cần, có thể trả timeline trong payload client detail và chỉ thêm write endpoint.
- Phạm vi MVP nên dừng ở một write endpoint interaction + một read path tối giản, tránh tách hẳn notes CRUD.

### Rủi ro / việc cần sửa trong code

- Sửa inconsistency của `AuditDatabaseService.log_activity(...)` với cột `metadata` / `meta_data` trước khi dùng thật.
- Thêm helper trong `ClientService` để append interaction atomically cùng cập nhật audit/activity.
- Xác nhận FE có cần màn timeline riêng hay chỉ cần client detail có history.

### Trạng thái hiện tại

- Plan design đủ để bắt đầu implement sau khi chốt UI/API expectation cuối cùng.

## TASK 4 - Clients / CRM Epic 4

### TASK 4.4 — Chuẩn hóa liên kết clients với listings và search

### Mục tiêu

Định nghĩa cách clients gắn với listings quan tâm, nhu cầu mua / thuê, hoặc các quan hệ dữ liệu cần thiết để search và chat có thể dùng lại một cách nhất quán.

### Phạm vi công việc

- Xác định kiểu liên kết MVP giữa client và listing theo schema hiện có:
  - `client_listings` để lưu listing broker đã gửi/chia sẻ cho client
  - `preference_json` để lưu preference liên quan loại BĐS, khu vực, ngân sách
  - `interaction_json` để lưu tín hiệu follow-up hoặc ghi chú ngắn
- Chuẩn hóa contract đọc dữ liệu liên kết:
  - client detail có thể trả các listing liên quan qua `client_listings`
  - listing detail có thể xem các client quan tâm nếu policy cho phép
- Chuẩn hóa cách truyền context cho search/chat:
  - client profile summary
  - nhu cầu và filter ưu tiên từ `preference_json`
  - lịch sử tương tác gần nhất từ `interaction_json`
- Xác định rule quyền truy cập:
  - chỉ người có quyền mới xem quan hệ client-listing
  - tenant scoping bắt buộc
- Chuẩn bị helper cho search shortlist sau này mà không làm lệch scope MVP.

### Output mong đợi

- Client có thể gắn với listing quan tâm hoặc preference cơ bản.
- Search/chat có thể dùng lại client context mà không cần query custom rời rạc.
- Liên kết dữ liệu rõ ràng, dễ mở rộng.

### Acceptance criteria

- Có thể lưu và đọc quan hệ client-listing ở mức MVP.
- Quan hệ giữa client và listing luôn bị scope theo tenant.
- Client detail trả về preference / listing interest nếu được phép.
- Không phải sửa lớn architecture khi mở rộng sang search/chat.

### Checklist theo dõi

- [x] Chốt mô hình liên kết client-listing MVP theo `client_listings`
- [x] Tận dụng `preference_json` / `interaction_json` cho preference và context
- [x] Implement helper gắn / bỏ listing đã gửi cho client
- [x] Chuẩn hóa API hoặc response include relation nếu cần
- [x] Tích hợp helper đọc client summary cho search/chat
- [x] Đảm bảo relation bị scope theo tenant
- [x] Review quyền truy cập các data liên quan

### Implementation notes

- Không nên làm recommendation engine trong Epic 4; chỉ cần lưu liên kết và preference.
- Ưu tiên tái sử dụng `client_listings`, `preference_json`, và `interaction_json` thay vì thêm bảng mới.
- Ưu tiên contract đọc ổn định hơn là tối ưu mô hình ngay từ đầu.

### Dependencies

- TASK 4.1, 4.2, 4.3
- Listings contract từ Epic 3
- Auth/tenant context từ Epic 2

### Trạng thái

- TASK 4.4: hoàn tất
- Đã chuẩn hóa link/unlink listing, client context cho search/chat, và test coverage

### Plan triển khai đề xuất

1. Chốt contract MVP cho client-listing relation
   - dùng `client_listings` làm nguồn quan hệ duy nhất
   - xác định read model nào cần trả trong client detail
   - xác định write model nào cần thêm vào client service

2. Rà soát lớp dữ liệu hiện có
   - `ClientDatabaseService`: đã có `list_sent_listings`, `already_sent`, nhưng chưa có helper tạo/xóa relation
   - `ClientService`: đã có ownership/tenant guard, phù hợp để đặt logic link/unlink
   - `ListingDatabaseService`: chỉ cần read-side support cho listing-centric view nếu scope MVP yêu cầu
   - `SearchDatabaseService`: cần helper đọc client context, chưa cần write logic mới

3. Thiết kế API tối thiểu
   - `POST /clients/{client_id}/listings/{listing_id}` để link listing sent/shared cho client
   - `DELETE /clients/{client_id}/listings/{listing_id}` để bỏ liên kết nếu UI cần
   - giữ `GET /clients/{client_id}/listings` và `GET /clients/{client_id}/listings/{listing_id}` làm read-path hiện có
   - nếu cần context cho search/chat, thêm helper service thay vì thêm router mới

4. Chuẩn hóa context cho search/chat
   - xây helper trả `summary`, `preference_json`, `interaction_json.events`, và sent listings gần nhất
   - dùng helper này ở search/chat khi cần gợi ý shortlist hoặc build prompt context
   - tránh tạo search engine mới trong Epic 4

5. Kiểm tra quyền và tenant scoping
   - broker chỉ thao tác trên client của mình
   - tenant admin/super admin có thể đọc theo policy hiện có
   - mọi query relation đều phải lọc theo tenant

6. Bổ sung test và seed nếu cần
   - test link/unlink listing
   - test duplicate link / missing relation / tenant scope
   - seed sample relation nếu muốn demo UI nhanh

### Ghi chú codebase cần bổ sung

- Thêm helper trong `ClientDatabaseService` để tạo/xóa `client_listings` thay vì chỉ đọc.
- Có thể cần một response schema nhỏ cho relation write result nếu UI cần xác nhận trạng thái.
- Nếu search/chat sẽ đọc client context thường xuyên, nên thêm 1 method service tập trung để đóng gói context thay vì để router tự ghép dữ liệu.
- Cần kiểm tra `listing_id` thuộc cùng tenant trước khi tạo relation để tránh cross-tenant link.

## TASK 3 - Listings domain Epic 3

### Trạng thái tổng hợp

- TASK 3.0: hoàn tất
- TASK 3.1: hoàn tất
- TASK 3.2: hoàn tất
- TASK 3.3: hoàn tất
- TASK 3.4: hoàn tất đủ dùng MVP

### Ghi chú

- Epic 3 listings domain đã xong ở mức MVP, gồm repository/service, CRUD API, import skeleton và audit trail.
- Nếu có listing work mới, hãy mở task mới thay vì tiếp tục coi Epic 3 là đang dở.
- Những mục còn để mở rộng sau MVP: audit cho row-level import và audit query surface riêng.

---

## TASK 5 - Search & Retrieval Epic 5

### Trạng thái tổng hợp

- TASK 5.1: hoàn tất (xây dựng SearchService & query schema)
- TASK 5.2: hoàn tất (triển khai API `POST /search` tìm kiếm listings theo filter và query)
- TASK 5.3: hoàn tất (lưu trữ lịch sử query vào `search_queries` và feedback click vào `search_feedback`)
- TASK 5.4: hoàn tất (chuẩn hóa data access thông qua `ListingDatabaseService`)

---

## TASK 6 - Chat Orchestration & Memory Epic 6

### Trạng thái tổng hợp

- TASK 6.1: hoàn tất (tạo chat service, quản lý vòng đời session/message)
- TASK 6.2: hoàn tất (triển khai LangGraph-based Orchestrator để điều phối luồng chatbot)
- TASK 6.3: hoàn tất (tích hợp Mem0 Service với Qdrant Vector DB cho long-term memory và rolling summary)
- TASK 6.4: hoàn tất (xây dựng PromptManager quản lý các prompt versioned)
- TASK 6.5: hoàn tất (ghi nhận audit/telemetry của chat request vào meta_data tin nhắn assistant)

---

## TASK 8 - Release Readiness Epic 8

### Trạng thái tổng hợp

- TASK 8.1: hoàn tất (cập nhật `docs/architecture/fastapi_llm_project_structure_plan.md` với cây thư mục thực tế, mapping module mới, và nhận diện Tech Debt).
- TASK 8.2: hoàn tất (Tạo checklist review và đánh giá risk/tech debt tại `docs/jira/sprint_review_handoff_checklist.md`).
- TASK 8.3: hoàn tất (Tạo test plan chuẩn cho các API quan trọng tại `docs/qa/core_api_test_plan.md`).
