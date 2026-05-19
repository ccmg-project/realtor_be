# Task plan — Epic 5 / TASK 5.3 Log search query and search feedback

## Goal

Lên kế hoạch triển khai logging cho search flow của Epic 5: ghi `search_queries`, ghi `search_feedback`, và giữ cho search API chính không bị ảnh hưởng nếu logging phụ thất bại.

## Scope for this session

- Rà soát code search/listing hiện tại để xác định gap so với TASK 5.3.
- Chốt event tối thiểu cần log và payload chuẩn hóa cho query/feedback.
- Xác định điểm gắn hook ở service/endpoint nào là hợp lý nhất.
- Kiểm tra truy vấn history theo broker/tenant nếu cần cho MVP.
- Ghi lại những thay đổi cần bổ sung ở router/service/repository/schema nếu task được implement sau.
- Cập nhật findings/progress sau khi nghiên cứu.

## Research notes so far

- `POST /search` là endpoint search chính cho MVP; `POST /search/feedback` là route phụ trợ hiện có.
- Query logging đã có best-effort hook trong `SearchService.search_listings(...)`, nhưng chỉ chạy khi payload là `SearchRequest`.
- Feedback logging hiện còn nằm ở router, nên nếu implement thật sẽ nên chuyển vào `SearchService` để giữ logic thống nhất.
- `SearchDatabaseService.list_by_broker(...)` đã đủ cho history tối thiểu theo broker + tenant.
- Payload query nên giữ `query_text`, `parsed_filters`, `intent`, `client_id`, `session_id`, tenant id, broker id.
- Payload feedback nên giữ `search_query_id`, `listing_id`, `feedback_type`, tenant id; validate type tối thiểu nếu product wants it.

## Current hypotheses

- `SearchDatabaseService` đã có `save_query(...)`, `save_feedback(...)`, và `list_by_broker(...)`, nên phần lớn work là wiring và contract alignment.
- `SearchService.search_listings(...)` đã có chỗ best-effort log query khi nhận `SearchRequest`, nhưng feedback flow hiện còn mỏng và nên được đẩy vào service method riêng để tránh logic nằm ở router.
- Logging nên lưu object normalized filters thay vì keyword thô, để dữ liệu `parsed_filters` hữu ích cho debugging và thống kê sau này.
- MVP event tối thiểu chỉ cần query executed + feedback submitted; chưa cần impression/dwell/ranking telemetry.
- Nếu task này chỉ là MVP, ưu tiên best-effort logging, không để failure của log làm hỏng search flow chính.

## Phases

### Phase 1 — Research current logging surface [in_progress]
- Read search router/service/schema/repository and search query/feedback models.
- Compare current implementation with Epic 5 / TASK 5.3 plan.
- Identify exact gap: missing feedback endpoint, missing service hook, payload mismatch, or history query gap.

### Phase 2 — Design logging contract [pending]
- Decide which events are mandatory for MVP.
- Define `SearchQuery` payload fields and `SearchFeedback` payload fields.
- Decide whether feedback should be a router endpoint, a service method, or both.
- Confirm error-handling policy for logging failures.

### Phase 3 — Implementation plan [pending]
- List the files that will need edits if we implement TASK 5.3.
- Note any schema/service helper additions needed for logging or history retrieval.
- Capture risk around tenant scope, null query context, and duplicate logs.

### Phase 4 — Verification plan [pending]
- Decide how to validate query logging, feedback logging, and history retrieval.
- Record target tests and smoke checks.
- Update progress log with the final implementation checklist.

## Decisions log

- Use `SearchDatabaseService` as the persistence layer for logs and feedback.
- Keep tenant scope enforcement in service logic.
- Prefer minimal API surface and best-effort logging for MVP.
- Search query logs should store normalized filter JSON, not just raw text.

## Risks / unknowns

- The current feedback route may not match the intended product contract for Epic 5.
- `SearchService.search_listings(...)` currently accepts both `SearchRequest` and `SearchFilters`; we need to confirm how much context should be persisted for each path.
- The listing/search flow may need a small schema or service change if feedback should reference query IDs from the main search response.
