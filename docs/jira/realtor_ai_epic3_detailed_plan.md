# Jira Plan chi tiết — Epic 3: Core domain: Listings

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 3, theo hướng đủ chi tiết để team có thể bắt đầu triển khai module listings ngay, không cần suy diễn thêm về phạm vi.

**Nguồn tham chiếu chính:**

- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/jira/realtor_ai_epic1_detailed_plan.md`
- `docs/jira/realtor_ai_epic2_detailed_plan.md`
- `docs/plan/task_plan.md`
- `docs/plan/api_inventory.md`
- `docs/database/schema.sql`
- `app/models/listing.py`
- `app/repositories/listing_repository.py`
- `app/services/listing.py`

**Nguyên tắc cho Epic 3:**

- Chỉ tập trung vào module listings cho MVP, không mở rộng sang search/chat/CRM ngoài phần tích hợp tối thiểu.
- Listings phải là nguồn dữ liệu chuẩn cho search, chat context và audit trail.
- Router mỏng, business logic nằm ở service, truy cập dữ liệu đi qua repository.
- Bắt buộc tôn trọng auth, RBAC và tenant isolation đã có ở Epic 2.
- Có thể code ngay sau khi hoàn thành epic này.
- Tránh over-engineering: không làm workflow listing phức tạp hơn nhu cầu MVP.

**Checklist tổng Epic 3:**

- [x] TASK 3.0 — Chuẩn hoá database dựa theo data crawl
- [x] TASK 3.1 — Thiết kế repository và service cho listings
- [ ] TASK 3.2 — Xây dựng API CRUD listings
- [x] TASK 3.3 — Bổ sung pipeline import listing ban đầu
- [x] TASK 3.4 — Đồng bộ audit trail cho thay đổi listings

**Ghi chú trạng thái:**
- TASK 3.4 được chốt là **done đủ dùng MVP**.
- Phần chưa làm thêm để mở rộng sau MVP: audit cho từng row import và query surface audit chuyên biệt theo listing/user.

---

## Epic 3 — Core domain: Listings

### Epic goal

Triển khai module listings làm nền cho search, chat, CRM và audit trong MVP. Đây là domain đầu tiên có dữ liệu nghiệp vụ thật, nên cần ổn định về model, repository, service và API contract.

### Definition of done

Epic 3 được xem là hoàn tất khi:

- Có repository/service cho listings hoạt động ổn định.
- Có bộ API CRUD listings cơ bản.
- Có validation request/response rõ ràng.
- Có pagination, filtering, sorting tối thiểu cho list endpoint.
- Có cơ chế xóa mềm hoặc trạng thái tương đương phù hợp với schema MVP.
- Có import pipeline skeleton để nhập dữ liệu listings ban đầu.
- Có audit log cho các thao tác thay đổi listing.
- Có thể dùng listings làm nguồn cho search/chat sau này mà không phải refactor lớn.

---

## TASK 3.0 — Chuẩn hoá database dựa theo data crawl

### Mục tiêu

Chuẩn hoá lại cấu trúc database (cụ thể là schema listings và các bảng liên quan) để đảm bảo lưu trữ đầy đủ, chính xác và tối ưu các trường dữ liệu được crawl từ các nguồn bên ngoài dựa trên file mẫu.

### Phạm vi công việc

- Phân tích cấu trúc dữ liệu crawl từ file `reference/crawl-data.json`:
  - Thông tin định danh & metadata (id, title, description, url, type, segment)
  - Thông tin vị trí (location: province, district, ward, street, number, address)
  - Thông tin giá (price: unit, value, absolute, status)
  - Hình ảnh (images array chứa các URL chất lượng khác nhau, avatar)
  - Đặc điểm BĐS (area, additional: front, room, toilet, floor, attribute)
  - Thông tin sở hữu & user (owner, agency, user object)
- Đối chiếu với schema hiện tại trong `docs/database/schema.sql` và `app/models/listing.py`.
- Thực hiện cập nhật schema:
  - Bổ sung các trường còn thiếu để mapping 1-1 nếu cần thiết (ví dụ JSON field cho `images`, `attributes`, `additional`).
  - Chuẩn hoá kiểu dữ liệu (decimal cho giá/diện tích, JSONB cho các config động).
  - Cập nhật các bảng phụ trợ nếu cần (ví dụ bảng `listing_images`, `locations`).
- Cập nhật tương ứng ở mức ứng dụng:
  - File SQL schema (`docs/database/schema.sql`).
  - SQLAlchemy Models (`app/models/listing.py`).
  - Lập script migration DB (nếu có dùng Alembic).

### Output mong đợi

- Schema database (SQL và ORM model) hỗ trợ đầy đủ các thuộc tính của dữ liệu crawl.
- Đảm bảo tính nhất quán và dễ mở rộng khi có thêm nguồn crawl khác.

### Acceptance criteria

- File `schema.sql` và `app/models/listing.py` được cập nhật đồng bộ.
- Có thể lưu trữ dữ liệu từ `crawl-data.json` mà không bị mất mát thông tin quan trọng.
- Vẫn tuân thủ kiến trúc đa khách hàng (tenant isolation) đã định sẵn.

### Checklist theo dõi

- [x] Phân tích `crawl-data.json` và lập bảng mapping
- [x] Chỉnh sửa `docs/database/schema.sql`
- [x] Chỉnh sửa `app/models/listing.py`
- [x] Review thiết kế schema mới với team

### Implementation notes

- Cân nhắc sử dụng kiểu dữ liệu JSONB cho các trường ít khi dùng để query trực tiếp (ví dụ `additional_info`, `raw_data`) nhưng cần lưu trữ.
- Các trường thường xuyên dùng để filter (giá, diện tích, location, type, status) phải là các cột riêng biệt có index.

### Dependencies

- Dữ liệu `reference/crawl-data.json`
- `docs/database/schema.sql`
- `app/models/listing.py`

---

## TASK 3.1 — Thiết kế repository và service cho listings

### Mục tiêu

Chuẩn hóa lớp repository và service cho listings, đảm bảo CRUD và các truy vấn cốt lõi có thể tái sử dụng cho search, chat, dashboard và các workflow sau này.

### Phạm vi công việc

- Rà soát model listings hiện tại trong `app/models/listing.py` và schema tương ứng trong `docs/database/schema.sql`.
- Xác định các field cốt lõi cho MVP:
  - tiêu đề / tên listing
  - mô tả
  - giá
  - diện tích
  - loại BĐS
  - địa chỉ / khu vực
  - trạng thái listing
  - tenant_id
  - owner/user tạo
  - timestamps
- Thiết kế repository API cho các thao tác chính:
  - create listing
  - get listing by id
  - list listings với filter
  - update listing
  - soft delete / status change
  - count / existence checks nếu cần
- Thiết kế service layer cho business logic:
  - validate input nghiệp vụ
  - chuẩn hóa default values
  - enforce ownership/tenant rule ở mức service
  - gọi repository để persistence
- Chuẩn hóa output contract cho service:
  - entity nội bộ
  - DTO / schema response
  - mapping sang API response
- Xác định chỗ gắn policy/tenant guard:
  - user có quyền xem listing nào
  - user có quyền sửa listing nào
  - tenant scoping khi query
- Chuẩn bị các helper cần thiết để search/chat có thể đọc dữ liệu listings qua cùng contract.

### Output mong đợi

- Có listing repository rõ ràng, dễ test.
- Có listing service tách biệt khỏi router.
- Có contract rõ cho CRUD và list queries.
- Có cơ chế filter theo tenant và ownership ngay từ đầu.

### Acceptance criteria

- Repository hỗ trợ đủ thao tác CRUD tối thiểu.
- Service không chứa query SQL/ORM lẫn lộn với controller.
- Query listings mặc định đã scope theo tenant.
- Ownership check được áp dụng cho các thao tác nhạy cảm nếu schema yêu cầu.
- Có thể inject repository/service vào router bằng dependency rõ ràng.

### Checklist theo dõi

- [x] Rà soát `app/models/listing.py` và đối chiếu `schema.sql`
- [x] Xác định listing field bắt buộc cho MVP
- [x] Implement repository create/get/list/update/delete
- [x] Implement filter query theo tenant / status / keyword / price / area nếu cần
- [x] Implement service layer cho nghiệp vụ listings
- [x] Chuẩn hóa mapping model -> response schema
- [x] Gắn ownership check cho thao tác update/delete nếu cần
- [x] Chuẩn bị contract dùng chung cho search/chat đọc listing data

### Implementation notes

- Nếu repository hiện tại đã có một phần logic, chỉ refactor những phần gây coupling hoặc khó test.
- Không để router gọi thẳng ORM/session nếu có thể tránh.
- Ưu tiên query rõ ràng, dễ đọc hơn là abstraction quá sâu.
- Nếu cần helper chung cho scope tenant, tái sử dụng helper đã có từ Epic 2.

### Dependencies

- Skeleton project từ Epic 1
- Auth, RBAC và tenant isolation từ Epic 2
- Schema listing trong `docs/database/schema.sql`

---

## TASK 3.2 — Xây dựng API CRUD listings

### Mục tiêu

Tạo bộ API quản lý listing theo phạm vi MVP: tạo, xem danh sách, xem chi tiết, cập nhật, xoá mềm hoặc đổi trạng thái tương đương.

### Phạm vi công việc

- Xây dựng router listings theo chuẩn FastAPI native style.
- Tạo endpoint CRUD cơ bản:
  - `GET /listings`
  - `POST /listings`
  - `GET /listings/{id}`
  - `PATCH /listings/{id}`
  - `DELETE /listings/{id}`
- Nếu product cần trạng thái thay vì xoá thật, tạo endpoint đổi trạng thái:
  - `PATCH /listings/{id}/status`
- Bổ sung request/response schemas cho listings.
- Thêm validation đầu vào:
  - giá hợp lệ
  - diện tích hợp lệ
  - trạng thái hợp lệ
  - các field bắt buộc cho create
- Thiết kế list endpoint hỗ trợ:
  - pagination
  - filtering cơ bản
  - sorting tối thiểu
  - keyword search đơn giản nếu phù hợp với repository
- Gắn auth/policy/tenant guard cho endpoint:
  - user phải đăng nhập
  - user phải có quyền phù hợp
  - dữ liệu bị scope theo tenant
- Chuẩn hóa lỗi nghiệp vụ:
  - listing không tồn tại
  - không đủ quyền
  - dữ liệu đầu vào không hợp lệ
  - không được truy cập ngoài tenant

### Output mong đợi

- Có bộ API CRUD listings chạy end-to-end.
- Có schema request/response ổn định.
- Có phân quyền rõ ràng theo role/permission/ownership.
- Có list endpoint đủ dùng cho UI và test.

### Acceptance criteria

- User có quyền hợp lệ tạo listing thành công.
- User xem được listing thuộc tenant của mình.
- User không được sửa/xoá listing ngoài scope cho phép.
- List endpoint có pagination và filter tối thiểu.
- Không có business logic dài trong router.

### Checklist theo dõi

- [x] Tạo `app/api/routers/listing.py` hoặc router tương đương
- [x] Tạo schema request/response cho listing create/update/detail/list
- [x] Implement `GET /listings`
- [x] Implement `POST /listings`
- [x] Implement `GET /listings/{id}`
- [x] Implement `PATCH /listings/{id}`
- [x] Implement `DELETE /listings/{id}` hoặc soft delete
- [x] Implement `PATCH /listings/{id}/status` nếu cần
- [x] Gắn permission guard cho từng endpoint
- [x] Gắn tenant guard vào tất cả query listing
- [x] Thêm pagination/filter/sort tối thiểu
- [x] Chuẩn hóa response lỗi cho listing not found / forbidden / invalid input

### Implementation notes

- Nên dùng cùng pattern dependency với auth/tenant/policy đã chốt ở Epic 2.
- Nếu soft delete được dùng, cần thống nhất field đánh dấu trạng thái xóa với schema hiện tại.
- Không nên đưa search nâng cao vào listing CRUD; search sẽ có epic riêng.
- Endpoint nên giữ payload gọn, tránh bơm quá nhiều field không cần cho MVP.

### Dependencies

- TASK 3.1
- Auth, RBAC, tenant isolation từ Epic 2
- API inventory trong `docs/plan/api_inventory.md`

---

## TASK 3.3 — Bổ sung pipeline import listing ban đầu

### Mục tiêu

Chuẩn bị cơ chế nhập dữ liệu listings từ file hoặc job nền để khởi động dữ liệu thực tế cho hệ thống.

### Phạm vi công việc

- Xác định hình thức import MVP:
  - upload file CSV/XLSX
  - import từ JSON payload
  - job nền gọi từ API nội bộ
- Thiết kế luồng import tối thiểu:
  - nhận file hoặc payload
  - validate dữ liệu đầu vào
  - map field sang model listing
  - ghi dữ liệu vào DB theo batch
  - trả kết quả import thành công / lỗi
- Chuẩn bị job status cho import:
  - queued
  - running
  - success
  - failed
  - partial success nếu cần
- Xử lý lỗi import:
  - thiếu field bắt buộc
  - field sai format
  - record trùng
  - tenant mapping sai
- Ghi log import để dễ debug dữ liệu nguồn.
- Nếu có background job skeleton ở Epic 7, import cần bám cùng contract job.

### Output mong đợi

- Có import flow skeleton có thể dùng để nạp dữ liệu listing ban đầu.
- Có trạng thái job hoặc log trạng thái rõ ràng.
- Có báo lỗi dữ liệu import dễ đọc.

### Acceptance criteria

- Có thể import một batch listing hợp lệ thành công.
- Dữ liệu sai format được báo lỗi rõ ràng.
- Import không làm hỏng dữ liệu tenant khác.
- Job/import log cho biết bản ghi nào thành công, bản ghi nào lỗi.

### Checklist theo dõi

- [x] Chốt format import MVP
- [x] Tạo schema validate input import
- [x] Implement parser/mapping field sang listing model
- [x] Implement batch insert/update tối thiểu
- [x] Tạo trạng thái job/import record nếu schema hỗ trợ
- [x] Log lỗi từng record hoặc từng batch
- [x] Đảm bảo import scope theo tenant
- [x] Chuẩn bị endpoint import listings nếu cần

### Implementation notes

- Nên giữ import đơn giản ở MVP, tránh làm đồng bộ real-time quá sớm.
- Nếu cần upload file, hãy tái sử dụng layer file/upload có sẵn hoặc tạo adapter riêng.
- Ưu tiên khả năng trace lỗi hơn là tối ưu tốc độ ngay từ đầu.

### Dependencies

- TASK 3.1, 3.2
- Job/background framework nếu đã có hoặc sẽ hoàn thiện ở Epic 7
- Schema import/job trong `docs/database/schema.sql`

---

## TASK 3.4 — Đồng bộ audit trail cho thay đổi listings

### Mục tiêu

Ghi nhận các hành động tạo/sửa/xóa listing vào audit log để phục vụ kiểm tra, truy vết và phân tích sau này.

### Phạm vi công việc

- Xác định các event listing cần audit:
  - create listing
  - update listing
  - delete listing / soft delete
  - status change
  - import listing nếu cần
- Thiết kế payload audit tối thiểu:
  - actor/user thực hiện
  - tenant id
  - resource type = listing
  - resource id
  - action
  - timestamp
  - before/after snapshot nếu schema cho phép
- Gắn audit event vào service layer thay vì router.
- Chuẩn hóa cách fail-safe khi audit ghi lỗi:
  - không làm hỏng transaction chính nếu không yêu cầu rollback
  - hoặc transaction đồng bộ nếu schema bắt buộc
- Chuẩn bị query audit cho debugging và vận hành.

### Output mong đợi

- Listing thay đổi nào cũng có dấu vết audit tối thiểu.
- Có thể truy vết ai đã thay đổi listing nào và khi nào.
- Audit được tách biệt khỏi business logic cốt lõi.

### Acceptance criteria

- Tạo/sửa/xóa listing đều sinh audit record.
- Audit record có đủ actor, resource, tenant, action.
- Audit không làm hỏng flow nghiệp vụ chính nếu logging phụ gặp lỗi.
- Có thể truy vấn audit theo listing hoặc user.

### Checklist theo dõi

- [x] Xác định event audit cho listing
- [x] Thiết kế audit payload chuẩn
- [x] Gắn audit hook vào service create/update/delete/status
- [ ] Ghi nhận import event nếu cần
- [x] Chuẩn hóa handling khi audit thất bại
- [ ] Kiểm tra truy vấn audit theo resource
- [x] Đảm bảo audit gắn đúng tenant và actor

### Implementation notes

- Nếu đã có audit repository/service riêng, hãy tái sử dụng thay vì tạo logic mới.
- Không đẩy audit sang router; service là nơi hợp lý nhất để ghi event nghiệp vụ.
- Nên ưu tiên dữ liệu audit đủ dùng cho debugging thực tế, không cần quá chi tiết ngay từ đầu.

### Dependencies

- TASK 3.1, 3.2
- Audit layer nếu đã có ở nền tảng dự án
- Auth/tenant context từ Epic 2

---

## Recommended implementation order

### Phase A — Domain foundation

1. TASK 3.0 — Chuẩn hoá database dựa theo data crawl
2. TASK 3.1 — Thiết kế repository và service cho listings
3. TASK 3.2 — Xây dựng API CRUD listings

### Phase B — Data onboarding

3. TASK 3.3 — Bổ sung pipeline import listing ban đầu

### Phase C — Observability

4. TASK 3.4 — Đồng bộ audit trail cho thay đổi listings

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — Listing repository & service

**Sub-tasks:**

- Rà soát listing schema và model
- Implement repository CRUD
- Implement filter query theo tenant
- Implement service layer và mapping response
- Thêm ownership rule nếu cần

### Story 2 — Listing CRUD APIs

**Sub-tasks:**

- Tạo router listings
- Tạo schemas create/update/detail/list
- Implement list/detail/create/update/delete
- Gắn auth/policy/tenant guard
- Thêm pagination/filter/sort

### Story 3 — Import listings

**Sub-tasks:**

- Chốt format import
- Tạo parser/validator
- Implement batch import flow
- Ghi log/job status
- Test dữ liệu sai format

### Story 4 — Audit trail

**Sub-tasks:**

- Xác định event audit
- Implement audit hook trong service
- Lưu actor/resource/tenant/action
- Verify truy vấn audit

---

## Suggested technical boundaries for Epic 3

### Nên làm

- Dùng repository/service tách bạch
- Scope tenant ở mọi query
- Có CRUD + filter cơ bản
- Ghi audit cho thao tác thay đổi
- Chuẩn bị contract để search/chat đọc listing data

### Không nên làm

- Làm search engine trong listing module
- Nhét business logic vào router
- Xây import framework quá phức tạp
- Bỏ qua tenant isolation khi list data
- Tối ưu ranking/AI search ngay ở epic này

---

## Definition of ready cho Epic 4

Epic 4 chỉ nên bắt đầu khi:

- Listing repository/service hoạt động ổn định
- CRUD listings đã có API contract rõ ràng
- Import pipeline tối thiểu đã có hoặc có skeleton rõ
- Audit trail listings đang hoạt động
- Team có thể dùng listings như nguồn dữ liệu chuẩn cho CRM và search

---

## Notes for Jira import

Nếu muốn import sang Jira, có thể tách file này thành:

- `Epic`
- `Story`
- `Sub-task`
- `Acceptance Criteria`
- `Dependencies`
- `Implementation notes`

File này đã viết theo format đủ để chuyển tiếp sang Jira gần như trực tiếp.
