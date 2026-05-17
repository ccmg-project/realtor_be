# Task plan — Epic 3 / TASK 3.4 Audit trail cho thay đổi listings

## Goal

Đồng bộ audit trail cho lifecycle của listing để có thể truy vết ai đã tạo/sửa/xoá/đổi trạng thái listing nào, khi nào, và thay đổi gì. Ưu tiên gắn audit ở service layer, giữ router mỏng, và không làm hỏng flow nghiệp vụ nếu audit ghi lỗi.

## Scope for this session

- Đọc contract hiện tại của listing service/repository/router và audit layer hiện có.
- Xác định event audit tối thiểu cho listings.
- Thiết kế payload audit chuẩn (actor, tenant, resource, action, before/after).
- Bổ sung hook audit vào service create/update/status/delete.
- Nếu import listing cũng cần audit, xác định cách ghi nhận tối thiểu.
- Cập nhật findings và progress sau mỗi bước.

## Current hypotheses

- Codebase đã có `AuditLog` ORM và `AuditDatabaseService` có thể tái sử dụng.
- Listing service hiện là nơi phù hợp nhất để emit audit events.
- MVP nên ghi audit đồng bộ trong cùng transaction nếu đơn giản, nhưng cần fail-safe: audit lỗi không nên kéo sập nghiệp vụ chính trừ khi schema/rule bắt buộc.

## Phases

### Phase 1 — Research and contract review [complete]
- Read listing model/repository/service/router, audit model/repository, and API inventory.
- Confirm existing audit helpers and current list of listing mutations.
- Identify the minimum audit events and required payload fields.

### Phase 2 — Design audit integration [complete]
- Define audit actions and payload mapping for each listing mutation.
- Decide sync vs fail-safe behavior for audit persistence.
- Decide whether import creates audit events per row or per job.

### Phase 3 — Implement audit hooks [complete]
- Add audit writes to create/update/status/delete flows.
- Reuse existing audit repository/service where possible.
- Ensure tenant/actor/resource metadata is always populated.

### Phase 4 — Verify and document [complete]
- Run lint/read diagnostics for edited files.
- Record findings and progress.
- Summarize scope, behavior, and any trade-offs.

## Decisions log

- Use the simplest audit contract that still supports debugging and traceability.
- Keep audit logic in service layer, not router.
- Prefer reusing existing audit repository/service instead of introducing a new abstraction.
- Best-effort audit semantics: audit failure does not block listing write flow in MVP.
- Do not instrument import row-level audit in this phase; keep scope to CRUD/status mutations.
- TASK 3.4 is marked **done đủ dùng MVP**.

## Risks / unknowns

- Whether `AuditDatabaseService` is already wired consistently with the project session helpers.
- Whether audit should be best-effort or transactional with the main listing write.
- Whether there is an existing audit query surface we should align with for listing events.
