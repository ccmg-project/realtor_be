# Findings

## Nguồn đã rà soát
- `docs/Realtor_AI_HLR_MVP.md`
- `docs/architecture/fastapi_llm_project_structure_plan.md`
- `docs/database/schema.sql`
- `docs/plan/task_plan.md`
- `docs/plan/api_inventory.md`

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

## Cần cập nhật tiếp
- `docs/plan/task_plan.md`: đổi phạm vi từ RBAC/PBAC sang RBAC-only.
- `docs/plan/api_inventory.md`: xoá/đổi các mục CRUD policy PBAC, thay bằng permission/role management và tenant guard.
- `docs/plan/progress.md`: ghi nhận cập nhật tài liệu và quyết định kiến trúc mới.
