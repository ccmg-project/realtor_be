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
