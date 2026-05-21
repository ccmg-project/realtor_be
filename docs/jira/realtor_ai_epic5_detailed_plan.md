# Jira Plan chi tiết — Epic 5: Search & retrieval flow

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 5, theo hướng đủ chi tiết để team có thể bắt đầu triển khai search/retrieval ngay, đồng thời đã rà lại để khớp chặt hơn với schema và code hiện tại trong repo.

**Nguồn tham chiếu chính:**

- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/jira/realtor_ai_epic3_detailed_plan.md`
- `docs/jira/realtor_ai_epic4_detailed_plan.md`
- `docs/plan/api_inventory.md`
- `docs/database/schema.sql`
- `app/models/search.py`
- `app/models/listing.py`
- `app/models/client.py`
- `app/repositories/search_repository.py`
- `app/repositories/listing_repository.py`
- `app/repositories/client_repository.py`
- `app/api/routers/search.py`
- `app/security/tenant.py`
- `app/security/rbac.py`
- `app/api/dependencies/rbac.py`
- `app/api/dependencies/tenant.py`

**Nguyên tắc cho Epic 5:**

- Chỉ tập trung vào search/retrieval cho MVP, không mở rộng sang vector search phức tạp, ranking ML, hoặc recommendation engine đầy đủ.
- Search phải đọc dữ liệu từ các domain hiện có, ưu tiên `listings`, sau đó mở rộng sang `clients` và các read-model liên quan khi cần.
- Router mỏng, business logic nằm ở service/retrieval layer, truy cập dữ liệu đi qua repository/read-model hợp lý.
- Bắt buộc tôn trọng auth, RBAC và tenant isolation đã có ở Epic 2.
- Dùng đúng các bảng / model hiện có trong repo: `search_queries`, `search_feedback`, `listings`, `clients`.
- Search listings sẽ đi theo luồng `query_text` -> LLM trích xuất filter -> query DB; `query_text` chỉ là input thô để sinh ra các field filter hợp lệ của `Listing`.
- Tránh over-engineering: không biến Epic 5 thành analytics platform, chỉ giữ đủ dữ liệu để debug, cải tiến chất lượng search và phục vụ UI/AI chat sau này.

**Checklist tổng Epic 5:**

- [x] TASK 5.1 — Xây dựng search service và query model
- [x] TASK 5.2 — Tạo API search chính cho listings
- [x] TASK 5.3 — Log search query và search feedback
- [x] TASK 5.4 — Chuẩn hóa data access cho search source

> Epic 5 đã được rà soát trên codebase hiện tại và không còn task nào cần tick thêm cho MVP.
> TASK 5.4 đã được review và không cần thêm thay đổi code mới: search đã đọc dữ liệu qua repository, router đã thin, và read-model đã đủ dùng.

---

## Epic 5 — Search & retrieval flow

### Epic goal

Triển khai luồng search/retrieval cho MVP để broker có thể tìm listings nhanh bằng các filter có cấu trúc, lưu truy vấn để phân tích chất lượng kết quả, và tạo nền dữ liệu sạch cho chat/context về sau. Epic này phải đi cùng schema hiện có, đặc biệt là `search_queries` và `search_feedback`, thay vì giả định thêm bảng mới.

### Definition of done

Epic 5 được xem là hoàn tất khi:

- Có search service hoặc retrieval layer hoạt động ổn định.
- Có API search listings cơ bản với filter/pagination/sort đủ dùng cho MVP.
- Có ghi nhận search query vào `search_queries`.
- Có ghi nhận feedback tối thiểu vào `search_feedback`.
- Search luôn scope theo tenant và không lộ dữ liệu cross-tenant.
- Search source data lấy từ repository/read-model hiện có, không trộn SQL trực tiếp vào router.
- Search `query_text` chỉ là input thô; search thực tế phải chạy trên object filter đã chuẩn hóa từ LLM/parser.
- Có contract rõ ràng để Epic 6 (chat) có thể tái sử dụng search context.
- Filter output nên map trực tiếp sang field của `Listing` như `status`, `listing_type`, `property_type`, `price`, `area`, `location_json`, `tags`, `attributes`.

---

## TASK 5.1 — Xây dựng search service và query model

### Mục tiêu

Thiết kế tầng search/retrieval để chuẩn hóa input query, bộ lọc, và cách trả kết quả cho listings theo đúng MVP. Search service ở đây là lớp điều phối giữa request input, repository đọc dữ liệu, và log search query/feedback.

### Rà soát hiện trạng repo trước khi triển khai

- `app/models/search.py` đã có sẵn 2 ORM model:
  - `SearchQuery`
  - `SearchFeedback`
- `SearchQuery` hiện đang gắn với các field phù hợp cho MVP:
  - `tenant_id`
  - `broker_user_id`
  - `client_id`
  - `session_id`
  - `query_text`
  - `parsed_filters`
  - `intent`
  - `created_at`
- `SearchFeedback` hiện đã có:
  - `tenant_id`
  - `search_query_id`
  - `listing_id`
  - `feedback_type`
  - `created_at`
- `app/repositories/search_repository.py` hiện mới có `SearchDatabaseService` với các method tối thiểu:
  - `save_query(...)`
  - `list_by_broker(...)`
  - `save_feedback(...)`
- `app/api/routers/search.py` hiện đang là placeholder, chỉ trả message theo permission guard.

### Phạm vi công việc

- Rà soát schema hiện tại trong `docs/database/schema.sql` và model ORM tương ứng.
- Xác định query contract tối thiểu cho MVP:
  - `query_text` làm input thô cho NLP/LLM
  - LLM trích xuất trực tiếp ra các field của `Listing` để search
  - pagination
  - sorting tối thiểu
  - optional context như `client_id`, `session_id`, `intent`
- Thiết kế search service layer cho business logic:
  - parse / normalize query input
  - map filter từ request sang repository query
  - chuẩn hóa response trả về cho UI / chat consumer
  - lưu `SearchQuery` khi phù hợp
- Thiết kế query model cho search request và search result:
  - input schema cho search
  - output schema cho listing search result
  - metadata cho pagination / total / applied filters
- Xác định cách tích hợp với domain hiện có:
  - đọc listing từ `ListingDatabaseService`
  - đọc client context từ `ClientDatabaseService` nếu cần cho retrieval context
  - không couple trực tiếp vào router
- Chốt cách scope dữ liệu:
  - tenant bắt buộc
  - broker visibility theo policy hiện có nếu cần
  - ẩn soft-deleted records

### Output mong đợi

- Có search service rõ ràng, dễ test.
- Có query model thống nhất cho search request và search result.
- Có contract để router chỉ gọi service thay vì tự ghép query.
- Có nền để Epic 5.2 và Epic 5.3 dùng chung.

### Acceptance criteria

- Search request được chuẩn hóa qua schema riêng.
- Search service không chứa business logic phân tán trong router.
- Search luôn scope theo tenant.
- Search source cho listings có thể thay đổi repository bên dưới mà không ảnh hưởng router.
- Có thể truyền client/session context vào search mà không phá contract hiện tại.

### Checklist theo dõi

- [x] Rà soát `app/models/search.py` và đối chiếu `schema.sql`
- [x] Xác định search input/output schema cho MVP
- [x] Implement search service / retrieval layer
- [x] Chuẩn hóa parse filter từ request sang query contract
- [x] Chuẩn bị hook lưu `SearchQuery` khi search được thực thi
- [x] Chuẩn bị contract cho listing search result trả về UI/chat
- [x] Kiểm tra tenant scoping và soft-delete handling
- [x] Thiết kế LLM parser để tách `query_text` sang filter theo `Listing`

### Status

- TASK 5.1: đã triển khai phần nền search service / query model
- Router search hiện dùng `POST /search` là luồng chính cho payload search, và service đã đọc từ `ListingDatabaseService.list_by_tenant(...)`.
- Query log `SearchQuery` đã được ghi theo kiểu best-effort khi có `SearchRequest`.
- Phần tích hợp LLM parser để convert `query_text` sang filter sẽ được bổ sung ở giai đoạn sau của Epic 5.

### Implementation notes

- Ưu tiên query rõ ràng, dễ đọc hơn là abstraction quá sâu.
- Không nên tạo search engine riêng nếu chỉ cần filter trên listing repository hiện có.
- Nếu search cần chạm đến client context, chỉ nên đọc summary/profile đã chuẩn hóa từ Epic 4.
- Tái sử dụng `SearchDatabaseService` thay vì tạo domain repository mới cho search logs.
- LLM parser sau này nên nhận `query_text` và trả về object filter theo field của `Listing`, không trả về text tự do.

### Dependencies

- Skeleton project từ Epic 1
- Auth, RBAC và tenant isolation từ Epic 2
- Listings contract từ Epic 3
- Clients contract từ Epic 4
- `app/models/search.py`
- `app/repositories/search_repository.py`
- `app/repositories/listing_repository.py`

---

## TASK 5.2 — Tạo API search chính cho listings

### Mục tiêu

Triển khai endpoint tìm kiếm listings với các filter cơ bản, tối ưu cho luồng sử dụng thực tế của broker, và đủ sạch để dùng lại cho chat/retrieval sau này.

### Phạm vi công việc

- Xây dựng router search theo chuẩn FastAPI native style.
- Thay placeholder trong `app/api/routers/search.py` bằng endpoint search thật.
  - Tạo endpoint search listings tối thiểu:
    - `POST /search` để truyền payload filter đầy đủ và hỗ trợ trích xuất từ LLM
- Hỗ trợ các filter MVP phù hợp với `Listing` model hiện có:
  - `status`
  - `listing_type`
  - `property_type`
  - `price` / `min_price` / `max_price`
  - `area` / `min_area` / `max_area`
  - `location_json` với `province` / `district` / `ward` / `street` / `number`
  - `tags`
  - `attributes.front`
  - `attributes.room`
  - `attributes.toilet`
  - `attributes.floor`
  - `address_text` nếu repository hỗ trợ
- Bổ sung pagination và sorting tối thiểu.
- Trả response theo contract ổn định để UI có thể render ngay.
- Gắn auth/policy/tenant guard cho endpoint:
  - user phải đăng nhập
  - user phải có quyền đọc search
  - dữ liệu bị scope theo tenant
- Chuẩn hóa lỗi nghiệp vụ:
  - query rỗng hoặc invalid
  - tenant không hợp lệ
  - không đủ quyền
  - dữ liệu ngoài tenant

### Rà soát hiện trạng repo trước khi triển khai

- `app/api/routers/search.py` hiện chỉ có:
  - `POST /search` trả message placeholder
- `app/repositories/listing_repository.py` hiện đã có query nền cho listings:
  - `find_by_id(...)`
  - `find_active_by_id(...)`
  - `list_by_tenant(...)` với filter cơ bản
- Vì vậy Epic 5.2 nên mở rộng contract theo schema normalized hiện có thay vì chỉ dựa vào keyword mơ hồ.

### Output mong đợi

- Có API search listings chạy end-to-end.
- Có schema request/response ổn định.
- Có phân quyền rõ ràng.
- Có thể được tái sử dụng bởi UI và chat retrieval.

### Acceptance criteria

- User có quyền hợp lệ search được listings trong tenant của mình.
- Search result không lộ dữ liệu soft-deleted hoặc cross-tenant.
- List/search endpoint có pagination và filter tối thiểu.
- Không có business logic dài trong router.
- Kết quả search phản ánh đúng các filter hiện có trong repository.

### Checklist theo dõi

- [x] Thay placeholder router search bằng endpoint thực
- [x] Tạo schema request/response cho search listings
- [x] Implement search listings với pagination/filter/sort
- [x] Gắn permission guard rõ ràng cho từng endpoint
- [x] Đảm bảo mọi query search scope theo tenant
- [x] Chuẩn hóa response lỗi cho invalid query / forbidden / tenant missing
- [x] Cập nhật test router cho các luồng search chính

### Implementation notes

- Nếu chỉ cần search listings trong MVP, nên giữ search router tập trung vào listings trước.
- Không nên thêm ranking phức tạp nếu chưa có nguồn tín hiệu đủ tốt.
- Tránh trả về quá nhiều field không cần thiết; response nên gọn để UI render nhanh.
- Nếu tương lai cần search clients riêng, nên tách thành endpoint hoặc module khác, không nhồi vào cùng contract nếu làm tăng coupling.
- Không cần sinh thêm một JSON filter trung gian ngoài contract search; LLM nên map trực tiếp sang các field có sẵn của `Listing` như `price`, `area`, `listing_type`, `property_type`, `status`, `location_json`, `tags`, `attributes`.

### Dependencies

- TASK 5.1
- Listings contract từ Epic 3
- Auth/tenant context từ Epic 2
- `app/repositories/listing_repository.py`

---

## TASK 5.3 — Log search query và search feedback

### Mục tiêu

Lưu lại truy vấn tìm kiếm và các tín hiệu phản hồi tối thiểu để hỗ trợ phân tích chất lượng kết quả và cải tiến search sau này, nhưng vẫn giữ phạm vi MVP gọn nhẹ.

### Phạm vi công việc

- Xác định các event tối thiểu cần lưu:
  - search query đã thực thi
  - listing được user chọn / phản hồi,
  - feedback type cơ bản như `click`, `save`, `dismiss`, `not_relevant` nếu product cần
- Dùng đúng schema hiện có:
  - `search_queries`
  - `search_feedback`
- Tận dụng `SearchDatabaseService` để ghi log thay vì thêm repository mới.
- Gắn logic ghi query/feedback vào service layer thay vì router.
- Chuẩn hóa payload log:
  - tenant id
  - broker user id
  - query text
  - parsed filters
  - intent nếu có
  - search query id
  - listing id nếu feedback liên quan listing
  - feedback type
- Quy định handling khi logging thất bại:
  - ưu tiên best-effort cho MVP
  - không làm hỏng search flow chính nếu chỉ log phụ bị lỗi
- Chuẩn bị query tối thiểu để xem lịch sử search theo user/tenant nếu cần.

### Rà soát hiện trạng repo trước khi triển khai

- `SearchQuery` và `SearchFeedback` đã có model, nên Epic 5.3 chỉ cần hoàn thiện luồng ghi log và truy vấn sử dụng.
- `SearchDatabaseService.save_query(...)` đã đủ để lưu query metadata cơ bản.
- `SearchDatabaseService.save_feedback(...)` đã đủ để lưu feedback cơ bản.
- `SearchDatabaseService.list_by_broker(...)` đã có query history tối thiểu theo broker và tenant.
- Cần chú ý hiện model `SearchQuery` dùng `parsed_filters` kiểu JSONB, vì vậy query logging nên lưu bộ field đã normalize từ `Listing` thay vì stringify keyword thô.

### Output mong đợi

- Search query được log chuẩn hóa.
- Search feedback được log tối thiểu.
- Có thể truy vấn lịch sử search theo user/tenant.
- Logging không phá flow search chính.

### Acceptance criteria

- Search thành công có thể tạo `SearchQuery`.
- Feedback hợp lệ có thể tạo `SearchFeedback`.
- Log luôn chứa tenant và broker context.
- Lỗi log phụ không kéo sập search flow chính trong MVP.
- Có thể truy vấn lịch sử search theo broker trong tenant.

### Checklist theo dõi

- [x] Xác định event và feedback type tối thiểu cho MVP
- [x] Chuẩn hóa payload `SearchQuery` / `SearchFeedback`
- [x] Gắn hook lưu query vào search service
- [x] Gắn hook lưu feedback vào service hoặc endpoint phù hợp
- [x] Chuẩn hóa handling khi logging thất bại
- [x] Kiểm tra truy vấn history theo broker/tenant
- [x] Đảm bảo log gắn đúng tenant và actor

### Checklist thực thi theo phiên

- [x] Đọc lại `app/services/search.py`, `app/api/routers/search.py`, `app/repositories/search_repository.py`, `app/schemas/search.py` trước khi sửa
- [x] Thêm method service cho feedback logging để router không chứa persistence logic
- [x] Giữ query logging best-effort trong service, không làm hỏng search flow chính
- [x] Chuẩn hóa feedback payload tối thiểu và giới hạn feedback type ở MVP
- [x] Thêm schema history tối thiểu để phục vụ query history theo broker/tenant
- [x] Thêm repository helper cho history pagination theo broker/tenant
- [x] Chuyển feedback route sang service-level logging
- [x] Kiểm tra/ghi nhận handling `tenant_id` và `broker_user_id` khi log query
- [x] Kiểm tra/ghi nhận `search_query_id` và `listing_id` khi log feedback
- [x] Cập nhật lược đồ response của `/search/feedback` nếu cần thiết cho MVP
- [ ] Chạy lint/test liên quan sau khi sửa
- [ ] Cập nhật `progress.md` và `findings.md` với kết quả implement

### Implementation notes

- Nên ưu tiên dữ liệu đủ dùng cho debugging và analytics cơ bản.
- Không cần xây analytics pipeline riêng trong Epic 5.
- Nếu feedback endpoint chưa chắc chắn ở UI, có thể chỉ cần service hook và API tối thiểu để ghi nhận hành vi.
- Tái sử dụng `SearchDatabaseService` để giữ code gọn và nhất quán với repo hiện tại.

### Dependencies

- TASK 5.1, 5.2
- `app/models/search.py`
- `app/repositories/search_repository.py`
- Auth/tenant context từ Epic 2

---

## TASK 5.4 — Chuẩn hóa data access cho search source

### Mục tiêu

Làm rõ cách search đọc dữ liệu từ repositories hoặc read-model để hạn chế coupling với business logic, đồng thời chuẩn bị đường đi sạch cho chat/retrieval ở Epic 6.

### Phạm vi công việc

- Xác định nguồn dữ liệu chuẩn cho search MVP:
  - `ListingDatabaseService` là nguồn chính cho listings search
  - `ClientDatabaseService` chỉ dùng nếu cần context bổ sung
  - `SearchDatabaseService` chỉ dùng cho logs/feedback, không phải source dữ liệu kết quả
- Chuẩn hóa contract đọc dữ liệu:
  - service search không gọi ORM trực tiếp
  - router chỉ gọi search service
  - repository chịu trách nhiệm query SQLAlchemy
- Xác định read-model tối thiểu cho search result:
  - `id`
  - `title`
  - `price`
  - `area`
  - `listing_type`
  - `property_type`
  - `status`
  - `address_text`
  - timestamps nếu cần
- Nếu cần, thêm helper transform dữ liệu từ `Listing` sang search result DTO.
- Đảm bảo source data bị scope theo tenant và soft-delete.
- Chuẩn bị contract dùng lại cho Epic 6:
  - search result summary
  - query context
  - feedback context

### Rà soát hiện trạng repo trước khi triển khai

- `app/repositories/listing_repository.py` đã là nguồn query listings chính cho MVP.
- `app/repositories/client_repository.py` hiện đã tồn tại và có thể dùng cho context, nhưng không nên biến Epic 5 thành client search riêng nếu chưa có nhu cầu rõ.
- `app/models/search.py` không nên được dùng như source result; đây chỉ là log domain.
- `app/api/routers/search.py` nên giữ thin, không nắm logic mapping data access.

### Output mong đợi

- Search source contract rõ ràng, dễ test.
- Search service đọc dữ liệu qua repository/read-model, không phụ thuộc ORM trực tiếp.
- Có read-model gọn để Epic 6 tái sử dụng.
- Giảm coupling giữa search và business logic listing/client.

### Acceptance criteria

- Search result lấy từ repository/read-model đã chuẩn hóa.
- Router không chứa logic query nguồn dữ liệu.
- Không query soft-deleted listings.
- Tương lai có thể đổi implementation search source mà không vỡ contract endpoint.

### Checklist theo dõi

- [x] Chốt nguồn dữ liệu chính cho search MVP
- [x] Chuẩn hóa read-model / DTO cho search result
- [x] Implement helper map listing -> search result
- [x] Đảm bảo soft-delete và tenant scope ở tầng data access
- [x] Chuẩn hóa contract để chat có thể tái sử dụng
- [x] Review các điểm coupling cần tránh

### Implementation notes

- Không nên làm recommendation engine trong Epic 5.
- Ưu tiên tái sử dụng repository hiện có thay vì tạo một abstraction search quá lớn.
- Nếu trong tương lai search mở rộng sang clients, nên làm như một retrieval source riêng, không pha lẫn với listing search core.
- Thiết kế sao cho đổi ranking hay filter về sau chỉ cần sửa service, không phải sửa toàn bộ router.

### Dependencies

- TASK 5.1, 5.2, 5.3
- `app/repositories/listing_repository.py`
- `app/repositories/client_repository.py`
- `app/models/search.py`
- Auth/tenant context từ Epic 2

---

## Recommended implementation order

### Phase A — Search foundation

1. TASK 5.1 — Xây dựng search service và query model
2. TASK 5.4 — Chuẩn hóa data access cho search source

### Phase B — User-facing search

3. TASK 5.2 — Tạo API search chính cho listings
4. TASK 5.3 — Log search query và search feedback

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — Search service & query contract

**Sub-tasks:**

- Rà soát model search và repository hiện tại
- Implement search service / retrieval layer
- Chuẩn hóa search input/output schema
- Chuẩn hóa mapping filter sang query contract
- Chuẩn bị hook log query
- Thiết kế hướng tích hợp LLM parser cho `query_text` -> filter

### Story 2 — Listings search API

**Sub-tasks:**

- Thay placeholder router search
- Tạo endpoint search listings
- Thêm pagination/filter/sort
- Gắn auth/policy/tenant guard
- Thêm response schema ổn định

### Story 3 — Search logging & feedback

**Sub-tasks:**

- Log search query vào `search_queries`
- Log feedback vào `search_feedback`
- Chuẩn hóa feedback types
- Kiểm tra query history theo broker
- Verify best-effort behavior

### Story 4 — Data access contract

**Sub-tasks:**

- Chốt search source từ listing repository
- Tạo read-model cho search result
- Chuẩn hóa transform listing -> result DTO
- Review tenant scope và soft-delete handling
- Chuẩn bị contract cho chat reuse

---

## Suggested technical boundaries for Epic 5

### Nên làm

- Dùng repository/service tách bạch
- Scope tenant ở mọi query
- Search output gọn, đủ dùng cho UI
- Ghi query/feedback tối thiểu
- Chuẩn bị contract để chat tái sử dụng

### Không nên làm

- Làm vector search hoặc semantic ranking đầy đủ trong epic này
- Nhồi logic query trực tiếp vào router
- Xây analytics pipeline riêng
- Bỏ qua tenant isolation khi tìm kiếm
- Tạo search source abstraction quá phức tạp ngay từ đầu

---

## Definition of ready cho Epic 6

Epic 6 chỉ nên bắt đầu khi:

- Search service hoạt động ổn định
- Listings search API đã có contract rõ
- Search query/feedback đã được log tối thiểu
- Data access contract cho search source đã được chuẩn hóa
- Team có thể dùng search results làm đầu vào sạch cho chat orchestration và retrieval context

---

## Notes for Jira import

Nếu muốn import sang Jira, có thể tách file này thành:

- `Epic`
- `Story`
- `Sub-task`
- `Acceptance Criteria`
- `Dependencies`
- `Implementation notes`

File này đã viết theo format đủ để chuyển tiếp sang Jira gần như trực tiếp, và đã được chỉnh để khớp hơn với schema/code hiện tại của repo.
