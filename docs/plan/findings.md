# Findings

## Nguồn đầu vào

- Schema MVP đã được chốt và xuất ra `docs/database/schema.sql`
- Có file hướng dẫn ngắn tại `docs/database/README.md`

## Đánh giá sơ bộ

- Schema đã gọn hơn đáng kể theo hướng MVP
- `users` là bảng trung tâm, `broker_settings` dùng `jsonb` để giảm bảng phụ
- RBAC + PBAC được thiết kế đủ để Super Admin cấu hình role / permission / policy
- Đã thêm các phần quan trọng còn thiếu: `user_sessions`, `search_queries.session_id`, `daily_stats`, `import_jobs`, `agent_memories`, `view_count`

## Ghi chú

- Schema hiện tại có seed data mẫu để bạn vẽ bảng và thử query nhanh
- Nếu cần tối ưu thêm, bước tiếp theo là chuẩn hóa index, unique constraints, và tách schema thành migration files
- Scope MVP đã đổi sang single-tenant; Booking và Multi-tenant không còn trong phạm vi hiện tại
- Đã tạo bản inventory chức năng/API đầu tiên tại `docs/plan/api_inventory.md` để làm nền coding
- Rà soát TASK 2.1 cho thấy login/auth core, forgot password, reset password đã được implement trong code hiện tại; còn cần chốt `reset_password_base_url` từ env và kiểm tra migration bảng reset token nếu schema DB thực tế chưa có

## Các sơ đồ còn thiếu cần vẽ

### Nhóm sơ đồ phân tích sản phẩm

- Use Case Diagram tổng quan cho 3 nhóm user: Broker, Tenant Admin, Super Admin
  - Đã tạo file draw.io import được tại `docs/diagram/use_case_diagram/realtor_ai_usecase.drawio`
  - Mỗi nhóm user được tô màu khác nhau để dễ phân biệt
- Use Case Diagram riêng cho từng module lớn nếu muốn tài liệu dễ đọc hơn: Search, CRM, Listing, Booking, Chat / Memory, Tenant / Multi-tenancy
- Nên tách thêm các diagram use case theo module để thể hiện rõ include/extend thay vì dồn tất cả vào một sơ đồ lớn
- Đã soạn các file module theo chuẩn Draw.io dựa trên `booking_module_usecase.drawio` làm mẫu XML chuẩn: `search_module_usecase.drawio`, `crm_module_usecase.drawio`, `listing_module_usecase.drawio`, `booking_module_usecase.drawio`, `chat_memory_module_usecase.drawio`, `tenant_module_usecase.drawio`
- Quan hệ `include/extend` hiện được gắn trực tiếp vào `mxCell` edge để kéo thả không bị lệch nhãn
- Domain/Context Diagram để thể hiện các khối chính của hệ thống và ranh giới tương tác

### Nhóm sơ đồ dữ liệu

- ERD tổng quan từ `docs/database/schema.sql`
- ERD chi tiết theo cụm nếu sơ đồ tổng bị quá rối, ví dụ: Auth & Tenant, CRM, Listing, Booking, Analytics
- Data Flow / Sync Flow cho pipeline import listing, đồng bộ index, và ghi log hoạt động

### Nhóm sơ đồ luồng nghiệp vụ

- Activity Diagram cho các luồng chính: tìm listing, tạo khách hàng, gửi listing cho khách, đặt lịch xem nhà
- Đã có bộ file draw.io cho activity diagram theo style thống nhất:
  - `docs/diagram/activity_diagram/search_activity.drawio`
  - `docs/diagram/activity_diagram/crm_client_activity.drawio`
  - `docs/diagram/activity_diagram/listing_share_activity.drawio`
  - `docs/diagram/activity_diagram/booking_activity.drawio`
  - `docs/diagram/activity_diagram/chat_context_activity.drawio`
  - `docs/diagram/activity_diagram/tenant_user_admin_activity.drawio`
- Các flow đều có swimlane theo vai trò (Actor/UI/Service/DB), decision branch, và nhánh lỗi cơ bản để map sang handler code sau này
- Sequence Diagram cho luồng AI Search / chat có ngữ cảnh
- Sequence Diagram cho luồng booking xem nhà
- Sequence Diagram cho luồng import listing và index đồng bộ

### Nhóm sơ đồ kiến trúc

- High-level Architecture Diagram của MVP
- Component Diagram cho các khối backend, search, chat memory, analytics, auth
- Deployment Diagram nếu cần mô tả môi trường chạy thực tế

### Nhóm sơ đồ bổ trợ

- State Diagram cho trạng thái listing, booking, client status nếu muốn làm rõ lifecycle
- Permission/RBAC/PBAC Matrix diagram hoặc bảng quyền nếu sơ đồ riêng không đủ trực quan

## TASK 2.2 research findings (bước đầu)

- Code hiện tại đã có `Permission` / `RolePermission` model và `PermissionDatabaseService` để tra cứu quyền theo `role_id` + `permission_code`.
- FastAPI dependencies đã tách sẵn: `UserDbDep`, `SessionDbDep`, `PasswordResetDbDep`, `PermissionDbDep`, nhưng `TenantIdDep` vẫn chỉ là placeholder và chưa có tenant resolver thật.
- `AuthService` đang trả `role_code` trong `AuthUserOut`, nên RBAC layer có thể bắt đầu từ role-based mapping trước khi mở sang PBAC phức tạp hơn.
- Chưa thấy policy service/guard riêng trong `app/policies/`; hiện `app/models/policy.py` mới chỉ là ORM model, chưa có logic kiểm quyền dùng lại cho router/service.
- `401`/`403` đã có khung error class trong `app/core/security.py`, phù hợp để chuẩn hóa deny-by-default cho task 2.2.
- Đã tạo `app/policies/access.py` cho helper policy dùng lại và `app/repositories/policy_repository.py` để đọc policy từ DB.
- Đã thêm demo guard `permission_guard()` vào `app/api/dependencies/permissions.py` và gắn thử vào route `/auth/me/permission-check` để có một điểm end-to-end cho permission check.
- Phạm vi cần ưu tiên cho task 2.2 là: định nghĩa role/permission MVP, policy helpers dùng chung, dependency/guard cho router, và mapping permission cho các endpoint auth/listing/client/search/chat sau này.
- Đã chuẩn hóa mapping quyền MVP trong code và thêm seed role/permission/user mẫu cho `SUPER_ADMIN`, `TENANT_ADMIN`, `BROKER`.

## Ghi chú mới cho TASK 2.2

- Đã chuẩn hóa `app/policies/access.py` theo hướng có `permission_code()`, `RESOURCE_ACTIONS`, `RESOURCE_GUARD_MAP` và các helper `can_read_listing`, `can_create_listing`, `can_manage_client`, `can_use_search`, `can_chat`.
- Đã có `TenantIdDep` thực thi thật ở `app/api/dependencies/tenant.py`, dùng current user làm nguồn tenant context mặc định.
- Đã tạo các router placeholder có RBAC guard cho `listings`, `clients`, `search`, `chat` và gắn vào `app/api/api.py` để có đường kiểm tra end-to-end.
- Cần bước tiếp theo là thay các placeholder bằng logic nghiệp vụ thật khi đi vào từng task module.
