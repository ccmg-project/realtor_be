# Jira Plan chi tiết — Epic 4: Core domain: Clients / CRM

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 4, theo hướng đủ chi tiết để team có thể bắt đầu triển khai module clients / CRM ngay, không cần suy diễn thêm về phạm vi.

**Nguồn tham chiếu chính:**

- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/jira/realtor_ai_epic1_detailed_plan.md`
- `docs/jira/realtor_ai_epic2_detailed_plan.md`
- `docs/jira/realtor_ai_epic3_detailed_plan.md`
- `docs/plan/api_inventory.md`
- `docs/database/schema.sql`
- `app/models/client.py`
- `app/repositories/client_repository.py`
- `app/api/routers/client.py`
- `app/models/audit.py`
- `app/repositories/audit_repository.py`
- `app/security/tenant.py`

**Nguyên tắc cho Epic 4:**

- Chỉ tập trung vào module clients / CRM cho MVP, không mở rộng sang automation, scoring, campaign, hoặc pipeline phức tạp.
- Clients phải là nguồn dữ liệu chuẩn cho follow-up, notes, client-listing interest, và chat context sau này.
- Router mỏng, business logic nằm ở service, truy cập dữ liệu đi qua repository.
- Bắt buộc tôn trọng auth, RBAC và tenant isolation đã có ở Epic 2.
- Có thể code ngay sau khi hoàn thành epic này.
- Tránh over-engineering: không làm CRM workflow phức tạp hơn nhu cầu MVP.

**Checklist tổng Epic 4:**

- [x] TASK 4.1 — Thiết kế model và service cho clients
- [x] TASK 4.2 — Xây dựng API CRUD clients
- [x] TASK 4.3 — Bổ sung activity log và interaction notes cho clients
- [x] TASK 4.4 — Chuẩn hóa liên kết clients với listings và search

> Epic 4 đã được rà soát trên codebase hiện tại và không còn task nào cần tick thêm cho MVP.

---

## Epic 4 — Core domain: Clients / CRM

### Epic goal

Triển khai module clients / CRM làm công cụ làm việc hằng ngày cho broker trong MVP. Đây là domain dữ liệu nghiệp vụ thứ hai sau listings, nên cần ổn định về model, repository, service và API contract để có thể mở rộng sang follow-up, notes, search, chat context và audit.

### Definition of done

Epic 4 được xem là hoàn tất khi:

- Có repository/service cho clients hoạt động ổn định.
- Có bộ API CRUD clients cơ bản.
- Có validation request/response rõ ràng.
- Có pagination, filtering, sorting tối thiểu cho list endpoint.
- Có activity log / interaction JSON cho client ở mức MVP.
- Có liên kết cơ bản giữa client và listings quan tâm qua `client_listings`.
- Có thể dùng clients làm nguồn dữ liệu cho search/chat sau này mà không phải refactor lớn.

---

## TASK 4.1 — Thiết kế model và service cho clients

### Mục tiêu

Chuẩn hóa lớp model, repository, và service cho clients để phục vụ CRUD, search cơ bản, và lưu lịch sử chăm sóc khách hàng theo đúng kiến trúc dự án.

### Phạm vi công việc

- Rà soát schema clients hiện tại trong `docs/database/schema.sql` và model ORM tương ứng.
- Xác định field cốt lõi cho MVP theo đúng schema hiện có:
  - `full_name`
  - `phone`
  - `email`
  - `customer_type`
  - `goal_type`
  - `budget_min`
  - `budget_max`
  - `status`
  - `summary`
  - `preference_json`
  - `interaction_json`
  - `tenant_id`
  - `broker_user_id`
  - `created_at`, `updated_at`, `deleted_at`
- Thiết kế repository API cho các thao tác chính:
  - create client
  - get client by id
  - list clients với filter
  - update client
  - soft delete
  - list client-listing relations (`client_listings`)
  - existence checks nếu cần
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
  - user có quyền xem client nào
  - user có quyền sửa client nào
  - tenant scoping khi query
- Chuẩn bị contract để các module sau như search, chat, task follow-up có thể đọc client data qua cùng một chuẩn.

### Output mong đợi

- Có client repository rõ ràng, dễ test.
- Có client service tách biệt khỏi router.
- Có contract rõ cho CRUD và list queries.
- Có cơ chế filter theo tenant và ownership ngay từ đầu.

### Acceptance criteria

- Repository hỗ trợ đủ thao tác CRUD tối thiểu.
- Service không chứa query SQL/ORM lẫn lộn với controller.
- Query clients mặc định đã scope theo tenant.
- Ownership check được áp dụng cho các thao tác nhạy cảm nếu schema yêu cầu.
- Có thể inject repository/service vào router bằng dependency rõ ràng.
- `client_listings` được dùng làm bảng liên kết chuẩn cho listing interest.

### Checklist theo dõi

- [x] Rà soát schema/model client và đối chiếu `schema.sql`
- [x] Xác định field bắt buộc cho MVP
- [x] Implement repository create/get/list/update/delete
- [x] Implement filter query theo tenant / status / keyword / phone / email nếu cần
- [x] Implement service layer cho nghiệp vụ clients
- [x] Chuẩn hóa mapping model -> response schema
- [x] Gắn ownership check cho thao tác update/delete nếu cần
- [x] Chuẩn bị contract dùng chung cho search/chat đọc client data

### Implementation notes

- Nếu repository hiện tại đã có một phần logic, chỉ refactor những phần gây coupling hoặc khó test.
- Không để router gọi thẳng ORM/session nếu có thể tránh.
- Ưu tiên query rõ ràng, dễ đọc hơn là abstraction quá sâu.
- Nếu cần helper chung cho scope tenant, tái sử dụng helper đã có từ Epic 2.

### Dependencies

- Skeleton project từ Epic 1
- Auth, RBAC và tenant isolation từ Epic 2
- Schema client trong `docs/database/schema.sql`
- Listing contract từ Epic 3 để chuẩn bị liên kết dữ liệu sau này

---

## TASK 4.2 — Xây dựng API CRUD clients

### Mục tiêu

Tạo bộ API quản lý client theo phạm vi MVP: tạo, xem danh sách, xem chi tiết, cập nhật, xoá mềm hoặc đổi trạng thái tương đương.

### Phạm vi công việc

- Xây dựng router clients theo chuẩn FastAPI native style.
- Tạo endpoint CRUD cơ bản:
  - `GET /clients`
  - `POST /clients`
  - `GET /clients/{id}`
  - `PATCH /clients/{id}`
  - `DELETE /clients/{id}`
- Nếu product cần trạng thái thay vì xoá thật, tạo endpoint đổi trạng thái:
  - `PATCH /clients/{id}/status`
- Bổ sung request/response schemas cho clients.
- Thêm validation đầu vào:
  - tên hợp lệ
  - phone/email hợp lệ nếu có
  - budget, nhu cầu, trạng thái hợp lệ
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
  - client không tồn tại
  - không đủ quyền
  - dữ liệu đầu vào không hợp lệ
  - không được truy cập ngoài tenant

### Output mong đợi

- Có bộ API CRUD clients chạy end-to-end.
- Có schema request/response ổn định.
- Có phân quyền rõ ràng theo role/permission/ownership.
- Có list endpoint đủ dùng cho UI và test.

### Acceptance criteria

- User có quyền hợp lệ tạo client thành công.
- User xem được client thuộc tenant của mình.
- User không được sửa/xoá client ngoài scope cho phép.
- List endpoint có pagination và filter tối thiểu.
- Không có business logic dài trong router.

### Checklist theo dõi

- [x] Rà soát router/schemas/service/repository hiện tại để xác nhận những phần đã có sẵn
- [x] Chuẩn hóa lại request/response schema cho client create/update/detail/list nếu còn thiếu field hoặc validation
- [x] Bổ sung validation nghiệp vụ cho phone/email/budget/status theo đúng MVP contract
- [x] Implement `GET /clients` với pagination và filter cơ bản ổn định
- [x] Bổ sung sorting tối thiểu cho list endpoint nếu UI cần
- [x] Rà soát `POST /clients`, `GET /clients/{id}`, `PATCH /clients/{id}`, `DELETE /clients/{id}` để bảo đảm contract thống nhất
- [x] Xác nhận `PATCH /clients/{id}/status` là endpoint cần giữ lại cho MVP hay gộp vào `PATCH /clients/{id}`
- [x] Gắn permission guard rõ ràng cho từng endpoint theo RBAC hiện có
- [x] Đảm bảo mọi query client đều scope theo tenant và ownership rule đúng với broker/tenant admin/super admin
- [x] Chuẩn hóa response lỗi cho client not found / forbidden / invalid input / tenant missing
- [x] Cập nhật test router để bao phủ luồng CRUD chính và các case lỗi quan trọng

### Trạng thái

- TASK 4.2: hoàn tất

### Implementation notes

- Code hiện tại đã có router, schema, service và repository cơ bản; task 4.2 chủ yếu là chuẩn hóa contract, siết validation, và bổ sung các khoảng trống còn thiếu so với spec.
- Nên dùng cùng pattern dependency với auth/tenant/policy đã chốt ở Epic 2.
- Nếu soft delete được dùng, cần thống nhất field đánh dấu trạng thái xóa với schema hiện tại.
- Nếu list endpoint cần sort, nên chốt danh sách field sort hợp lệ ngay trong schema để tránh query tự do.
- Không nên đưa search nâng cao vào client CRUD; search sẽ có epic riêng.
- Endpoint nên giữ payload gọn, tránh bơm quá nhiều field không cần cho MVP.

### Dependencies

- TASK 4.1
- Auth, RBAC, tenant isolation từ Epic 2
- API inventory trong `docs/plan/api_inventory.md`

---

## TASK 4.3 — Bổ sung activity log và interaction JSON cho clients

### Mục tiêu

Cho phép broker cập nhật `interaction_json` và lưu lại lịch sử tương tác tối thiểu để phục vụ follow-up, theo dõi tiến độ, và truy vết sau này.

### Phạm vi công việc

- Xác định các loại interaction tối thiểu cho MVP:
  - note nội bộ
  - cuộc gọi
  - email
  - tin nhắn
  - follow-up task nếu schema hỗ trợ
- Tận dụng các trường hiện có trong schema:
  - `interaction_json` trên `clients`
  - `audit_logs` / `activity_logs` cho dấu vết thay đổi
- Chỉ mở rộng bảng / model / relation nếu thực sự cần cho MVP sau này.
- Chuẩn hóa payload interaction/audit:
  - actor/user tạo
  - tenant id
  - client id
  - loại interaction hoặc action
  - nội dung tóm tắt trong `interaction_json`
  - timestamp
  - metadata bổ sung nếu cần
- Gắn logic cập nhật `interaction_json` và audit hook vào service layer thay vì router.
- Chuẩn hóa cách fail-safe khi ghi note / activity log lỗi:
  - không làm hỏng transaction chính nếu không yêu cầu rollback
  - hoặc transaction đồng bộ nếu schema bắt buộc
- Chuẩn bị query audit/activity history cho giao diện CRM và debugging.

### Output mong đợi

- Có thể ghi chú cho client.
- Có timeline / history tối thiểu cho client.
- Có dấu vết tương tác đủ dùng cho broker làm việc hàng ngày.

### Acceptance criteria

- Tạo / cập nhật client có thể sinh activity record nếu cần.
- Có thể thêm note vào client độc lập.
- Activity record có đủ actor, resource, tenant, action.
- Activity log không làm hỏng flow nghiệp vụ chính nếu logging phụ gặp lỗi.
- Có thể truy vấn lịch sử theo client hoặc user.

### Checklist theo dõi

- [x] Xác định event audit/activity cho client
- [x] Thiết kế payload interaction / audit chuẩn
- [x] Gắn audit hook vào service create/update/status
- [x] Gắn logic cập nhật `interaction_json` nếu cần
- [x] Chuẩn hóa handling khi logging thất bại
- [x] Kiểm tra truy vấn history theo resource
- [x] Đảm bảo activity gắn đúng tenant và actor

### Implementation notes

- Nếu đã có audit repository/service riêng, hãy tái sử dụng thay vì tạo logic mới.
- Không đẩy activity sang router; service là nơi hợp lý nhất để ghi event nghiệp vụ.
- Nên ưu tiên dữ liệu đủ dùng cho debugging và CRM thực tế, không cần quá chi tiết ngay từ đầu.
- Trong repo hiện tại, ưu tiên `interaction_json` trên `clients` thay vì thêm bảng note mới.

### Dependencies

- TASK 4.1, 4.2
- Audit layer nếu đã có ở nền tảng dự án
- Auth/tenant context từ Epic 2

---

## TASK 4.4 — Chuẩn hóa liên kết clients với listings và search

### Mục tiêu

Định nghĩa cách clients gắn với listings quan tâm, nhu cầu mua / thuê, hoặc các quan hệ dữ liệu cần thiết để search và chat có thể dùng lại một cách nhất quán.

### Phạm vi công việc

- Xác định kiểu liên kết MVP giữa client và listing theo schema hiện có:
  - `client_listings` để lưu listing broker đã gửi/chia sẻ cho client
  - `preference_json` để lưu preference liên quan loại BĐS, khu vực, ngân sách
  - `interaction_json` để lưu tín hiệu follow-up hoặc ghi chú ngắn
- Chuẩn hóa contract đọc dữ liệu liên kết:
  - client detail có thể trả các listing liên quan qua `client_listings`
  - listing detail có thể xem các client quan tâm nếu policy cho phép
- Chuẩn hóa cách truyền context cho search/chat:
  - client profile summary
  - nhu cầu và filter ưu tiên từ `preference_json`
  - lịch sử tương tác gần nhất từ `interaction_json`
- Xác định rule quyền truy cập:
  - chỉ người có quyền mới xem quan hệ client-listing
  - tenant scoping bắt buộc
- Chuẩn bị helper cho search shortlist sau này mà không làm lệch scope MVP.

### Output mong đợi

- Client có thể gắn với listing quan tâm hoặc preference cơ bản.
- Search/chat có thể dùng lại client context mà không cần query custom rời rạc.
- Liên kết dữ liệu rõ ràng, dễ mở rộng.

### Acceptance criteria

- Có thể lưu và đọc quan hệ client-listing ở mức MVP.
- Quan hệ giữa client và listing luôn bị scope theo tenant.
- Client detail trả về preference / listing interest nếu được phép.
- Không phải sửa lớn architecture khi mở rộng sang search/chat.

### Checklist theo dõi

- [x] Chốt mô hình liên kết client-listing MVP theo `client_listings`
- [x] Tận dụng `preference_json` / `interaction_json` cho preference và context
- [x] Implement helper gắn / bỏ listing đã gửi cho client
- [x] Chuẩn hóa API hoặc response include relation nếu cần
- [x] Tích hợp helper đọc client summary cho search/chat
- [x] Đảm bảo relation bị scope theo tenant
- [x] Review quyền truy cập các data liên quan

### Implementation notes

- Không nên làm recommendation engine trong Epic 4; chỉ cần lưu liên kết và preference.
- Ưu tiên tái sử dụng `client_listings`, `preference_json`, và `interaction_json` thay vì thêm bảng mới.
- Ưu tiên contract đọc ổn định hơn là tối ưu mô hình ngay từ đầu.

### Dependencies

- TASK 4.1, 4.2, 4.3
- Listings contract từ Epic 3
- Auth/tenant context từ Epic 2

---

## Recommended implementation order

### Phase A — Domain foundation

1. TASK 4.1 — Thiết kế model và service cho clients
2. TASK 4.2 — Xây dựng API CRUD clients

### Phase B — CRM value add

3. TASK 4.3 — Bổ sung activity log và interaction notes cho clients
   - Đã hoàn thành MVP: append timeline vào `clients.interaction_json.events`, thêm endpoint write/read, seed dữ liệu mẫu, và test router.
   - Còn lại cho tương lai: nếu UI cần màn note riêng hoặc history CRUD đầy đủ thì mở task mới, không coi đây là blocker của TASK 4.3.
4. TASK 4.4 — Chuẩn hóa liên kết clients với listings và search
   - Đã hoàn thành MVP: link/unlink `client_listings`, client context read model, router endpoints, và test coverage.

### Epic 4 completion note

- Codebase hiện tại đã đáp ứng đầy đủ Epic 4 cho phạm vi MVP.
- Không có task Epic 4 nào còn thiếu checklist sau lần rà soát này.

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — Client repository & service

**Sub-tasks:**

- Rà soát client schema và model
- Implement repository CRUD
- Implement filter query theo tenant
- Implement service layer và mapping response
- Thêm ownership rule nếu cần

### Story 2 — Client CRUD APIs

**Sub-tasks:**

- Tạo router clients
- Tạo schemas create/update/detail/list
- Implement list/detail/create/update/delete
- Gắn auth/policy/tenant guard
- Thêm pagination/filter/sort

### Story 3 — Notes & activity history

**Sub-tasks:**

- Xác định loại interaction tối thiểu
- Implement note/activity persistence
- Gắn hook trong service
- Tạo endpoint hoặc helper để thêm note
- Verify history query

### Story 4 — Client-listing linkage

**Sub-tasks:**

- Chốt mô hình liên kết MVP
- Tạo schema/model cho relation
- Implement helper gắn listing quan tâm
- Chuẩn hóa response include relation
- Review tenant scope và access rule

---

## Suggested technical boundaries for Epic 4

### Nên làm

- Dùng repository/service tách bạch
- Scope tenant ở mọi query
- Có CRUD + filter cơ bản
- Ghi activity/note cho thao tác quan trọng
- Chuẩn bị contract để search/chat đọc client data

### Không nên làm

- Làm CRM automation trong module này
- Nhét business logic vào router
- Xây workflow follow-up quá phức tạp
- Bỏ qua tenant isolation khi list data
- Tối ưu hóa scoring / recommendation ngay ở epic này

---

## Definition of ready cho Epic 5

Epic 5 chỉ nên bắt đầu khi:

- Client repository/service hoạt động ổn định
- CRUD clients đã có API contract rõ ràng
- Notes / interaction history tối thiểu đã có hoặc có skeleton rõ
- Client-listing linkage đã có contract đầu tiên
- Team có thể dùng clients như nguồn dữ liệu chuẩn cho search và chat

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
