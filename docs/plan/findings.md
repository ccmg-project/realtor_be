# Findings

## Nguồn đã rà soát
- `docs/Realtor_AI_HLR_MVP.md`
- `docs/architecture/fastapi_llm_project_structure_plan.md`
- `docs/database/schema.sql`
- `docs/plan/task_plan.md`
- `docs/plan/api_inventory.md`
- `app/models/listing.py`
- `app/repositories/listing_repository.py`
- `app/services/auth.py`

## Kết luận chính về phạm vi quyền
- MVP hiện tại nên chuyển sang **RBAC-only** cho kiểm soát truy cập nghiệp vụ.
- Không giữ lớp cấu hình **PBAC** ở cấp product MVP để tránh phức tạp hoá thiết kế, vận hành và tài liệu.
- `schema.sql` hiện còn bảng `policies`, nhưng đây là dấu vết của hướng PBAC trước đó; khi chốt RBAC-only cần xem lại có nên giữ bảng này như dữ liệu mở rộng tương lai hay loại khỏi scope MVP.
- TASK 2.2 đã được triển khai theo hướng helper/dependency guard, không cần tiếp tục nghiên cứu PBAC như một nhánh chính của plan.

## Kết luận chính về database
- Schema MVP đã có đủ lõi cho: `tenants`, `roles`, `users`, `user_sessions`, `permissions`, `role_permissions`, `listings`, `clients`, `chat_sessions`, `chat_messages`, `search_queries`, `audit_logs`, `daily_stats`, `import_jobs`, `sync_jobs`.
- Với RBAC-only, trọng tâm phần auth sẽ là: `users` ↔ `roles` ↔ `permissions` ↔ `role_permissions`.
- Tenant isolation vẫn là một lớp kiểm soát riêng, nhưng không cần triển khai theo mô hình PBAC linh hoạt trong MVP.

## Kết luận chính về cấu trúc dự án
- Tài liệu kiến trúc FastAPI đã mô tả tương đối đúng hướng module hóa.
- Cần chỉnh lại cách gọi trong tài liệu từ `RBAC/PBAC` sang `RBAC + tenant isolation`.
- Cần làm rõ `policies/` chỉ giữ nếu thật sự cần cho tương lai; còn MVP nên ưu tiên `roles.py`, `permissions.py`, `rbac.py`, `tenant_isolation.py`, `ownership.py`.

## Cập nhật cho TASK 3.2
- `app/models/listing.py` đã có ORM model cho `listings` và `import_jobs`, trong đó `Listing` đã mang đủ trường cốt lõi cho CRUD MVP: tenant, ownership, title, description, price, area, listing_type, property_type, status, location_json, geo, tags, attributes, media, source fields, view_count, timestamps và soft delete.
- `app/repositories/listing_repository.py` đã có DAO cho create / update / find / list / soft delete / import jobs, nhưng chưa phải router API hoàn chỉnh.
- `app/services/auth.py` cho thấy pattern service hiện tại ưu tiên business logic ở service layer và repository chỉ làm persistence, nên TASK 3.2 cần giữ router mỏng đúng theo pattern này.
- Inventory hiện tại đã liệt kê rõ `/listings` và các filter/query params nên phần plan của TASK 3.2 có thể bám trực tiếp vào đó.

## Việc cần chốt trước khi code TASK 3.2
- Quyết định `DELETE /listings/{id}` là soft delete chuẩn hay chuyển status thay thế.
- Quy ước ownership chính cho broker là `owner_user_id` hay `created_by` trong policy update/delete.
- Chốt bộ filter tối thiểu cho list endpoint để không vượt scope MVP.

## Cập nhật status listing theo MVP
- HLR MVP quy định status listing là: `draft`, `active`, `inactive`, `sold`, `rented`.
- Code trước đó đang dùng `paused` và `archived`, đây là lệch so với HLR.
- Đã sửa `ListingService.ALLOWED_STATUSES` để khớp với tài liệu MVP.
