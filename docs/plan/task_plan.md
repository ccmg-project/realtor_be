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
- Phase 3: đang thực hiện (đã có use case + activity chính)
- Phase 4: chưa bắt đầu
- Phase 5: hoàn tất (kiến trúc FastAPI + plan cấu trúc thư mục)
- Phase 6: hoàn tất (refactor models, openapi, xóa file cũ, fix jwt)
- Phase 7: hoàn tất (tách nhỏ DatabaseService theo domain)
- Phase 8: hoàn tất (research auth/RBAC/tenant cho TASK 2.2)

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

## TASK 3.2 - Xây dựng API CRUD listings

### Mục tiêu

Triển khai bộ API CRUD cho listings theo đúng contract của Epic 3, bám sát repository/service đã có, giữ router mỏng và đảm bảo tenant isolation + RBAC + ownership guard.

### Phạm vi công việc

- Rà lại contract hiện có trong `app/models/listing.py`, `app/repositories/listing_repository.py`, `app/services/listing.py` và inventory ở `docs/plan/api_inventory.md`.
- Chốt router FastAPI cho listings với các endpoint MVP:
  - `GET /listings`
  - `POST /listings`
  - `GET /listings/{id}`
  - `PATCH /listings/{id}`
  - `DELETE /listings/{id}`
  - `PATCH /listings/{id}/status` nếu cần dùng status thay cho delete thật
- Thiết kế request/response schemas đủ dùng cho list/detail/create/update/delete.
- Gắn dependency auth, tenant guard, permission guard và ownership check theo vai trò.
- Chuẩn hóa pagination, filter, sort tối thiểu cho list endpoint.
- Map lỗi nghiệp vụ rõ ràng: not found, forbidden, invalid input, out of tenant scope.
- Kiểm tra wiring router vào `app/api/api.py` và style import theo project hiện tại.

### Kết quả mong đợi

- Có plan triển khai rõ ràng để bắt đầu code ngay mà không phải suy diễn lại phạm vi.
- Router listings bám service/repository, không nhét business logic vào endpoint.
- List endpoint đủ dùng cho UI và test end-to-end.
- Quy ước quyền truy cập rõ ràng giữa `super_admin`, `tenant_admin`, `broker`.

### Checklist thực thi

- [ ] Đọc lại contract listings trong model/repository/service
- [ ] Đọc lại API inventory để chốt endpoint MVP
- [ ] Thiết kế schemas create/update/detail/list
- [ ] Tạo router `app/api/routers/listings.py` hoặc cập nhật router tương đương
- [ ] Implement `GET /listings`
- [ ] Implement `POST /listings`
- [ ] Implement `GET /listings/{id}`
- [ ] Implement `PATCH /listings/{id}`
- [ ] Implement `DELETE /listings/{id}` hoặc soft delete
- [ ] Implement `PATCH /listings/{id}/status` nếu product chọn hướng status-driven
- [ ] Gắn auth / RBAC / tenant / ownership guard
- [ ] Thêm validation và response lỗi chuẩn
- [ ] Chạy lint/test liên quan sau khi code xong

### Rủi ro / điểm cần chốt trước khi code

- Cần xác nhận delete là soft delete hay hard delete theo schema MVP cuối.
- Cần chốt listing owner là `created_by` hay `owner_user_id` trong rule quyền sửa/xoá.
- Cần xác nhận list filter nào là bắt buộc cho MVP, tránh làm router quá rộng.

### Dependencies

- TASK 3.1 đã hoàn tất
- Auth / RBAC / tenant isolation từ Epic 2
- `docs/plan/api_inventory.md`
- `app/services/listing.py`
- `app/repositories/listing_repository.py`
