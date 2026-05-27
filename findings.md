# Findings

## Current focus

TASK 5.3 is about logging search query and feedback for Epic 5, not changing the main search contract. The MVP goal is `search flow -> best-effort query log -> optional feedback log` with tenant-safe persistence.

## Search logging codebase review

### What already exists

- `app/models/search.py` already defines `SearchQuery` and `SearchFeedback` ORM models.
- `app/repositories/search_repository.py` already exposes `save_query(...)`, `list_by_broker(...)`, and `save_feedback(...)`.
- `app/services/search.py` already has best-effort query logging inside `_write_query_log(...)` when the payload is `SearchRequest`.
- `app/api/routers/search.py` already exposes a `/search/feedback` route, though it is currently thin and directly calls the repository through the service dependency.
- `app/schemas/search.py` already carries normalized filters, query text, and optional context fields that can be stored in logs.
- `docs/plan/api_inventory.md` confirms `POST /search` is the MVP search endpoint and `POST /search/feedback` is the only existing feedback route.

### Current behavior observed

- Search query logging is best-effort and does not block the search response if persistence fails.
- The current query log stores normalized filters via `parsed_filters`, which aligns with the Epic 5 guidance better than storing raw keyword text alone.
- Feedback logging currently happens in the router flow rather than through a dedicated service method, so the separation of concerns is not fully clean yet.
- `list_by_broker(...)` already provides a minimal history query path for broker + tenant scoped search logs.
- The current feedback route only returns `{saved: 0|1}` and does not validate or expose a typed payload, so it is minimal but not yet a clean contract.

## Gap analysis for TASK 5.3

- The core persistence models and repository methods already exist, so the remaining work is mostly contract alignment and wiring.
- The biggest likely gap is a cleaner service-level API for feedback logging, so the router does not contain persistence logic directly.
- Another gap to verify is whether the current feedback payload should be expanded or constrained to the MVP event types described in the plan.
- It is still unclear whether query history needs a dedicated endpoint now or whether the repository method is enough for later UI/admin usage.
- The service currently only logs when the payload is `SearchRequest`; if the system later uses `SearchFilters` directly, query logging will not happen for that path unless the hook is broadened.

## TASK 5.3 design decisions

### 1) Event tối thiểu

- **Search query executed**: tạo một `SearchQuery` record mỗi khi search request thật được thực thi thành công ở service layer.
- **Search feedback submitted**: tạo một `SearchFeedback` record khi broker gửi phản hồi cho một search query đã tồn tại.
- MVP không cần thêm event phụ như impression, dwell time, hay ranking explainability.
- Feedback type MVP nên giới hạn ở nhóm có giá trị phân tích cao và dễ hiểu: `click`, `save`, `dismiss`, `not_relevant`.

### 2) Payload chuẩn hóa

#### `SearchQuery`

Nên chuẩn hóa payload lưu theo nguyên tắc “đủ để debug và phân tích, không lưu dữ liệu thừa”. Các field nên có:

- `tenant_id`
- `broker_user_id`
- `query_text`
- `parsed_filters`
- `intent`
- `client_id` nếu có
- `session_id` nếu có

`parsed_filters` nên là JSON đã normalize từ request, gồm các filter thực sự dùng cho search như status, price, area, property/listing type, tag, range fields, và `location_json` khi có location parts. Không cần nhét raw request đầy đủ vào log.

#### `SearchFeedback`

Nên lưu tối thiểu:

- `tenant_id`
- `search_query_id`
- `listing_id` nếu feedback gắn với một listing cụ thể
- `feedback_type`

Nếu sau này cần mở rộng, có thể thêm source/context, nhưng MVP chưa cần.

### 3) Rule xử lý lỗi logging

- Logging phải là **best-effort**.
- Search chính **không được fail** chỉ vì `save_query(...)` hoặc `save_feedback(...)` thất bại.
- Nếu log query lỗi, vẫn trả response search bình thường.
- Nếu log feedback lỗi, endpoint nên trả trạng thái an toàn nhưng không làm hỏng luồng UI chính; với MVP có thể trả `saved: 0` hoặc tương đương.
- Chỉ catch lỗi ở phần persistence phụ, không nuốt lỗi search business logic chính.
- Tenant scope vẫn phải được kiểm tra trước khi log để tránh ghi dữ liệu sai tenant.

### 4) Ranh giới service/router

- Router chỉ nên nhận request, enforce permission, rồi gọi service.
- Service chịu trách nhiệm normalize payload và gọi repository log.
- Repository chỉ lo persistence, không chứa rule nghiệp vụ.
- Nếu cần history query, service/repository đã có `list_by_broker(...)` đủ dùng cho MVP.

## Risks / open questions

- Whether additional query history response shaping is needed for UI consumption.
- Whether the normalized filter payload should preserve enough location detail without leaking unused null fields.

## Implementation notes for TASK 5.3

### Files likely to change

- `app/services/search.py`
  - add/keep service-level feedback logging
  - keep query logging best-effort in the same class
  - centralize normalization so router stays thin
- `app/api/routers/search.py`
  - keep route payloads typed and delegate to `SearchService`
  - avoid direct repository writes from router
- `app/schemas/search.py`
  - keep `SearchFeedbackRequest` as the typed contract
  - keep `SearchFeedbackResult` explicit instead of bare dicts
  - keep history schemas ready for later query endpoint work if needed
- `app/repositories/search_repository.py`
  - no structural change required for MVP, but may need helper methods if we later add history filters or lookups by query id
- `app/models/search.py`
  - no model change required for MVP because `search_queries` and `search_feedback` already exist

### Hooks / wiring points

- `SearchService.search_listings(...)` should remain the hook for logging `SearchQuery` after a successful search execution.
- `SearchService.log_feedback(...)` should own `SearchFeedback` persistence and return a typed saved/not-saved result.
- Router endpoints should only parse input, enforce permission, and call service methods.
- `list_by_broker(...)` is the current history hook and is enough for broker/tenant scoped read access if a history endpoint is added later.

### Shape of the future implementation

- Query logging hook stays tied to `SearchRequest` only, unless we intentionally want to log `SearchFilters`-only flows later.
- Feedback logging should accept typed request payloads rather than loose query params.
- Logging failures should be swallowed only inside the logging helper/service method, not in the route or core search logic.

## Implementation note for later

- Keep logging best-effort so search remains reliable even if persistence briefly fails.
- Keep tenant scoping in the search service/repository layer and avoid logging directly from UI-facing code where possible.
- Prefer storing structured normalized filter payloads in `parsed_filters`.
- If TASK 5.3 is implemented, prefer moving feedback persistence into `SearchService` and leaving the router as a thin transport layer.

## Client CRM bugs

- `append_interaction` in `client_repository.py` had a dirty tracking issue where `interaction_json` was updated in place but not flagged as modified, leading to the interaction log silently failing to persist to the database. Fixed using `flag_modified(client, "interaction_json")`.
