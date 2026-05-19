# Task plan — Epic 4/5 sync and completion check

## Goal

Rà soát Epic 4 và Epic 5 để xác nhận task nào đã hoàn thành nhưng chưa được tick trong Jira, rồi đồng bộ lại trạng thái cho đúng với codebase hiện tại.

## Scope for this session

- Rà soát toàn bộ Epic 4 và 5 để tìm task đã xong nhưng Jira chưa tick.
- Đồng bộ lại checkbox Jira cho đúng trạng thái thực tế của codebase.
- Cập nhật planning files để phản ánh Epic 4/5 đã hoàn thành cho MVP.

## Research notes so far

- Epic 4 checklist đã trùng với trạng thái codebase hiện tại: CRUD clients, interaction/timeline, client-listing linkage, client context.
- Epic 5 checklist cũng trùng với trạng thái codebase hiện tại: search service, search API, logging/feedback, search source normalization.
- `ListingDatabaseService.list_by_tenant(...)` đang là nguồn query listings chính cho MVP.
- `SearchService.search_listings(...)` hiện đã gọi repository để đọc listings, không query ORM trực tiếp.
- `SearchResultItem` đã là DTO read-model gọn và có `from_attributes=True`, đủ để map từ `Listing` sang response.
- `search` router hiện chỉ gọi service, nên giữ được lớp thin theo yêu cầu task.
- `SearchDatabaseService` chỉ nên phục vụ logs/feedback, không nên trở thành source kết quả search.
- Kết luận hiện tại: không thấy gap code nào bắt buộc phải sửa thêm cho Epic 4/5 ở mức MVP.

## Current hypotheses

- TASK 5.4 nhiều khả năng không cần thay đổi lớn ở router, mà chủ yếu là chuẩn hóa contract và tách rõ read-model/mapping.
- Có thể cần một helper map listing -> search result để tránh rải `SearchResultItem.model_validate(...)` vào nhiều nơi khi Epic 6 tái sử dụng.
- Search source contract nên tập trung vào fields ổn định như `id`, `title`, `price`, `area`, `listing_type`, `property_type`, `status`, `address_text`, `created_at`, `updated_at`, `deleted_at`.
- Tenant scoping và soft-delete đã được enforce ở `ListingDatabaseService.list_by_tenant(...)`, nhưng cần xác nhận mọi path search đều đi qua method này.
- Nếu Epic 6 sẽ dùng lại read-model, nên chuẩn bị một DTO/transformer rõ ràng hơn là phụ thuộc trực tiếp vào ORM entity.

## Phases

### Phase 1 — Research current data access surface [completed]
- Read search router/service/schema/repository and listing repository/model.
- Compare current implementation with Epic 4/5 plans.
- Identify exact gap: missing abstraction, missing helper mapping, or unwanted coupling.
- Result: no mandatory code change needed for MVP.

### Phase 2 — Design search source contract [completed]
- Decide the minimum read-model fields and ownership of the mapping helper.
- Confirm whether `SearchResultItem` is sufficient or should be split into a dedicated domain DTO.
- Define how Epic 6 should reuse the search source contract.
- Result: current contract is already acceptable for MVP; no split needed now.

### Phase 3 — Implementation plan [completed]
- List the files that would need edits if Epic 4/5 still required work.
- Note any repository/service helper additions needed for mapping or source abstraction.
- Capture risk around tenant scope, soft-delete, and future ranking/filter changes.
- Result: no implementation required for current Epic 4/5 MVP.

### Phase 4 — Verification plan [completed]
- Decide how to validate search source contract and read-model consistency.
- Record target tests and smoke checks.
- Update progress log with the final implementation checklist.
- Result: verification is a review-only confirmation; no code test changes were necessary.

## Decisions log

- Use `ListingDatabaseService` as the primary source for listings search results.
- Keep search router thin; do not move data-access logic into the router.
- Prefer a small read-model/DTO for search results so Epic 6 can reuse it.
- Ensure soft-delete and tenant scope stay enforced in repository/service layer.
- Epic 4 and Epic 5 do not require additional code changes right now.

## Risks / unknowns

- Some future search use cases may need enrichment from `ClientDatabaseService`, but Epic 5 should not broaden scope prematurely.
- If ranking or multi-source retrieval is added later, the current `list_by_tenant(...)` contract may need an additional abstraction layer.
- For current Epic 4/5 MVP, none of the above blocks completion.
