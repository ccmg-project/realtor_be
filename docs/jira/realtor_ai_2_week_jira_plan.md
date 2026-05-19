# Jira Plan — Khởi động dự án Realtor AI Copilot MVP trong 2 tuần

**Mục tiêu:** Chuẩn bị và khởi động dự án theo cấu trúc FastAPI + LLM đã chốt trong `docs/architecture/fastapi_llm_project_structure_plan.md`, bám sát MVP single-tenant và schema hiện có.

**Phạm vi MVP ưu tiên:**
- Auth + RBAC + tenant isolation + ownership guard
- Listings
- Clients / CRM
- Search
- Chat có ngữ cảnh + memory
- Audit / activity log
- Import / sync job nền
- Healthcheck / observability cơ bản

**Nguyên tắc chia việc:**
- Mỗi epic bám một cụm giá trị sản phẩm hoặc nền tảng kỹ thuật.
- Task được viết theo hướng có thể đưa thẳng vào Jira.
- Mỗi task có mô tả ngắn, rõ đầu ra, đủ để triển khai trong 2 tuần.
- Các hạng mục “later” không đưa vào sprint 2 tuần này.

---

## Epic 1 — Project foundation & architecture skeleton

**Epic goal:** Tạo bộ khung dự án đủ sạch để team bắt đầu code theo đúng flow và module boundaries.

### TASK 1.1 — Chuẩn hóa skeleton FastAPI theo native style
**Description:**
Tạo cấu trúc thư mục backend theo hướng `api/`, `services/`, `orchestrator/`, `repositories/`, `policies/`, `infrastructure/` và thống nhất cách đặt tên module để team bắt đầu implement không bị lẫn trách nhiệm.

**Output:**
- Cấu trúc source code chuẩn
- Các entrypoint cơ bản
- Quy ước module boundaries rõ ràng

### TASK 1.2 — Thiết lập dependency injection và config runtime
**Description:**
Xây dựng layer config cho môi trường local/dev/prod, đồng thời chuẩn bị dependency injection cho database, repository, service, và orchestrator.

**Output:**
- Config theo env
- DI container hoặc dependency provider rõ ràng
- Base wiring cho app lifecycle

### TASK 1.3 — Thiết lập logging, healthcheck và chuẩn vận hành tối thiểu
**Description:**
Tạo healthcheck endpoint, logging format chuẩn, và bộ khung observability tối thiểu để dự án có thể chạy an toàn trong giai đoạn đầu.

**Output:**
- `/health` hoặc endpoint tương đương
- Structured logging
- Cấu hình vận hành cơ bản

### TASK 1.4 — Khởi tạo tài liệu dev setup cho team
**Description:**
Viết tài liệu ngắn gọn mô tả cách chạy backend local, cấu hình env, và các prerequisite để giảm thời gian onboard cho team.

**Output:**
- Hướng dẫn local setup
- Danh sách env cần thiết
- Quy trình chạy project lần đầu

---

## Epic 2 — Authentication, RBAC & tenant isolation

**Epic goal:** Đảm bảo hệ thống có lớp bảo vệ nền tảng trước khi mở các module nghiệp vụ.

### TASK 2.1 — Implement đăng nhập và xác thực người dùng
**Description:**
Xây dựng flow authentication cho user nội bộ của sàn, ưu tiên đơn giản, dễ test, và sẵn sàng mở rộng cho các flow auth khác về sau.

**Output:**
- Login flow
- Token/refresh token handling
- Base auth middleware/dependency

### TASK 2.1A — Implement quên mật khẩu (forgot password)
**Description:**
Cho phép user nhập email để hệ thống tạo token reset mật khẩu và gửi link reset qua email (Google App/SMTP), không tiết lộ email có tồn tại hay không.

**Output:**
- Forgot password endpoint
- Reset token generation and expiry
- Email sending flow qua Google App/SMTP

### TASK 2.1B — Implement reset mật khẩu qua email
**Description:**
Cho phép user đặt lại mật khẩu bằng token reset hợp lệ, đồng thời vô hiệu hóa token cũ và các phiên đăng nhập liên quan nếu cần.

**Output:**
- Reset password endpoint
- Token validation flow
- Password update + session invalidation handling

### TASK 2.2 — Implement RBAC policy layer
**Description:**
Tạo policy layer để kiểm soát quyền truy cập theo vai trò và theo hành động cụ thể trong từng module, đúng hướng tách `policies/` trong architecture.

**Output:**
- Role checks
- Permission checks
- Policy helpers dùng được ở router/service
- Ownership checks cho resource cá nhân

### TASK 2.3 — Bảo vệ tenant isolation cho toàn bộ request
**Description:**
Thiết kế và áp dụng cơ chế đảm bảo dữ liệu chỉ truy cập trong phạm vi tenant hiện tại, đặc biệt cho clients, listings, chat, và audit.

**Output:**
- Tenant context per request
- Data scoping rule
- Guard chống cross-tenant access
- Quy ước fallback khi tenant không hợp lệ

### TASK 2.4 — Chuẩn hóa seed user/role cho môi trường dev
**Description:**
Tạo bộ dữ liệu dev tối thiểu cho admin và user nghiệp vụ để team có thể test nhanh các API cần quyền.

**Output:**
- Seed role/user cơ bản
- Mapping quyền mẫu
- Tài khoản dev để test nhanh

---

## Epic 3 — Core domain: Listings

**Epic goal:** Triển khai module listings làm nền cho search, chat, và CRM.

### TASK 3.1 — Thiết kế repository và service cho listings
**Description:**
Chuẩn hóa lớp repository và service cho listings, đảm bảo CRUD và các truy vấn cốt lõi có thể dùng lại ở search và chat.

**Output:**
- Listing repository
- Listing service
- Contract rõ ràng giữa persistence và business logic

### TASK 3.2 — Xây dựng API CRUD listings
**Description:**
Tạo bộ API quản lý listing theo phạm vi MVP: tạo, xem danh sách, xem chi tiết, cập nhật, xóa mềm hoặc trạng thái tương đương.

**Output:**
- Listing CRUD endpoints
- Validation request/response
- Pagination/filter cơ bản

### TASK 3.3 — Bổ sung pipeline import listing ban đầu
**Description:**
Chuẩn bị cơ chế nhập dữ liệu listings từ file hoặc job nền để khởi động dữ liệu thực tế cho hệ thống.

**Output:**
- Import job skeleton
- Trạng thái job
- Logging lỗi import

### TASK 3.4 — Đồng bộ audit trail cho thay đổi listings
**Description:**
Ghi nhận các hành động tạo/sửa/xóa listing vào audit log để phục vụ kiểm tra và phân tích sau này.

**Output:**
- Audit events cho listing actions
- Gắn metadata người thực hiện
- Trace được thay đổi chính

---

## Epic 4 — Core domain: Clients / CRM

**Epic goal:** Có module khách hàng đủ dùng cho broker làm việc hằng ngày.

### TASK 4.1 — Thiết kế model và service cho clients
**Description:**
Tạo lớp model/service/repository cho client để phục vụ CRUD, tìm kiếm, và liên kết với các hoạt động chăm sóc khách hàng.

**Output:**
- Client repository
- Client service
- Contract rõ ràng cho CRUD và search

### TASK 4.2 — Xây dựng API CRUD clients
**Description:**
Triển khai API quản lý khách hàng theo phạm vi MVP với các trường nghiệp vụ cốt lõi và validation đủ dùng.

**Output:**
- Client CRUD endpoints
- Pagination/filter/search cơ bản
- Response schema ổn định

### TASK 4.3 — Bổ sung activity log và interaction notes cho clients
**Description:**
Cho phép ghi chú hoặc lưu interaction summary để broker theo dõi lịch sử làm việc với khách hàng.

**Output:**
- Notes / interaction history
- Timeline đơn giản cho khách hàng
- Audit event tương ứng

### TASK 4.4 — Chuẩn hóa liên kết clients với listings và search
**Description:**
Đảm bảo client có thể gắn với listing quan tâm, query liên quan, hoặc các hành động follow-up trong luồng nghiệp vụ.

**Output:**
- Link model/relationship
- API hoặc service helper hỗ trợ kết nối data
- Dễ dùng cho chat/search sau này

---

## Epic 5 — Search & retrieval flow

**Epic goal:** Có luồng tìm kiếm hoạt động tốt để phục vụ user nghiệp vụ và làm nền cho AI chat. Epic này sẽ đi theo hướng `query_text` -> LLM trích xuất filter -> query DB, tức là LLM không search trực tiếp mà chuyển `query_text` thành các field filter của `Listing` trước khi service query dữ liệu.

### TASK 5.1 — Xây dựng search service và query model
**Description:**
Thiết kế tầng search để chuẩn hóa input query, bộ lọc, và cách trả kết quả cho listings/clients theo đúng MVP. Task này là nền cho luồng `query_text` -> LLM -> filter JSON -> query DB, nên schema/filter contract phải sẵn sàng cho bước trích xuất LLM sau này.

**Output:**
- Search service
- Query model
- Filter/sort/pagination contract

### TASK 5.2 — Tạo API search chính cho listings
**Description:**
Triển khai endpoint tìm kiếm listings với các filter cơ bản, tối ưu cho luồng sử dụng thực tế của broker. API này sẽ nhận `query_text` và filter đã chuẩn hóa từ LLM parser (giai đoạn sau) rồi query DB.

**Output:**
- Search endpoint
- Response chuẩn cho UI/API consumer
- Có khả năng mở rộng ranking sau này

### TASK 5.3 — Log search query và search feedback
**Description:**
Lưu lại truy vấn tìm kiếm và các tín hiệu phản hồi tối thiểu để hỗ trợ phân tích và cải tiến chất lượng kết quả.

**Output:**
- Search query log
- Metadata user/tenant/session
- Cấu trúc đủ cho analytics cơ bản

### TASK 5.4 — Chuẩn hóa data access cho search source
**Description:**
Làm rõ cách search đọc dữ liệu từ repositories hoặc read-model để hạn chế coupling với business logic.

**Output:**
- Search data access contract
- Tách rõ đọc dữ liệu và xử lý nghiệp vụ
- Flow dễ kiểm thử

---

## Epic 6 — Chat orchestration, memory & prompt registry

**Epic goal:** Triển khai chat có ngữ cảnh cho MVP theo đúng kiến trúc FastAPI + LLM + orchestrator, đồng thời bám sát schema/code hiện tại trong repo.

**Tài liệu triển khai chi tiết:**
- `docs/jira/realtor_ai_epic6_detailed_plan.md`

### TASK 6.1 — Tạo chat service và chat session lifecycle
**Description:**
Xây dựng luồng tạo phiên chat, lưu message, và quản lý trạng thái hội thoại theo đúng `chat_sessions` và `chat_messages` hiện có để hỗ trợ các use case MVP.

**Output:**
- Chat session model/service
- Message persistence
- Session lifecycle rõ ràng

### TASK 6.2 — Implement orchestrator graph cho chat
**Description:**
Tách logic điều phối chat thành orchestrator/graph riêng để xử lý context, memory, và response generation mà không đẩy logic vào router.

**Output:**
- Chat graph skeleton
- Node structure cơ bản
- Input/output state rõ ràng

### TASK 6.3 — Thiết kế memory summary và long-term memory flow
**Description:**
Cài đặt cơ chế summary hội thoại ngắn hạn và memory dài hạn tách biệt, tận dụng `summary_text` và `context_json` trên `ChatSession` để giữ chat gọn và dễ debug.

**Output:**
- Summary flow
- Memory update flow
- Quy tắc reset/sync bộ đếm hội thoại

### TASK 6.4 — Thiết lập prompt registry và versioning
**Description:**
Tổ chức prompt theo version, tránh hardcode trong service, và chuẩn bị cơ chế trace được prompt version đã dùng cho từng response.

**Output:**
- Prompt registry
- Prompt versioning strategy
- Cách inject prompt variables theo context

### TASK 6.5 — Ghi audit/telemetry cho chat requests
**Description:**
Lưu metadata quan trọng của chat để theo dõi chất lượng, debug prompt, và đối chiếu hành vi hệ thống, ưu tiên best-effort để không làm hỏng flow chat chính.

**Output:**
- Chat request logs
- Trace prompt version / model / latency
- Dễ debug trong giai đoạn triển khai đầu

---

## Epic 7 — Jobs, sync & background processing

**Epic goal:** Chuẩn bị lớp nền cho các tác vụ xử lý nền cần thiết trong MVP.

### TASK 7.1 — Tạo framework cho background jobs
**Description:**
Thiết lập khung chạy job nền cho import, sync, và các tác vụ không nên chạy trực tiếp trong request.

**Output:**
- Job runner skeleton
- Job status model
- Cách retry / fail handling tối thiểu

### TASK 7.2 — Implement import/sync job cho dữ liệu đầu vào
**Description:**
Xây dựng job nhập dữ liệu listings hoặc đồng bộ dữ liệu từ nguồn ngoài theo phạm vi MVP.

**Output:**
- Import/sync flow
- Log trạng thái job
- Gắn được với audit trail

### TASK 7.3 — Bổ sung monitoring cho job
**Description:**
Theo dõi trạng thái job, lỗi và thời gian chạy để dễ vận hành ở giai đoạn đầu.

**Output:**
- Job metrics tối thiểu
- Endpoint hoặc bảng trạng thái job
- Rule xử lý lỗi rõ ràng

---

## Epic 8 — Release readiness & project handoff

**Epic goal:** Chốt đủ tài liệu và kiểm tra để dự án có thể bắt đầu sprint triển khai tiếp theo.

### TASK 8.1 — Đồng bộ tài liệu architecture với code skeleton
**Description:**
Đối chiếu tài liệu kiến trúc với cấu trúc code thực tế để đảm bảo team không lệch hướng khi implement.

**Output:**
- Tài liệu cập nhật
- Mapping module giữa docs và code
- Ghi chú phần còn thiếu

### TASK 8.2 — Tạo checklist review cho sprint kế tiếp
**Description:**
Chuẩn bị checklist review để chuyển từ phase khởi động sang phase build feature mà không bỏ sót nền tảng quan trọng.

**Output:**
- Checklist handoff
- Danh sách blocker/risk
- Ưu tiên cho sprint kế tiếp

### TASK 8.3 — Chuẩn hóa test plan cho core APIs
**Description:**
Tạo test plan tối thiểu cho auth, listings, clients, search, chat để team biết cần verify gì sau khi implement.

**Output:**
- Danh sách test cases tối thiểu
- Luồng verify chức năng chính
- Dễ dùng cho QA/dev

---

## 2-week execution suggestion

### Week 1
- Epic 1: Foundation & architecture skeleton
- Epic 2: Auth, RBAC, tenant isolation
- Epic 3: Listings core
- Bắt đầu Epic 4: Clients core

### Week 2
- Hoàn thiện Epic 4
- Epic 5: Search & retrieval
- Epic 6: Chat orchestration, memory & prompts
- Epic 7: Jobs & sync
- Epic 8: Release readiness & handoff

---

## Jira import note

Nếu bạn muốn, mình có thể chuyển tiếp file này sang một format sát Jira hơn nữa, ví dụ:
- `Epic / Story / Sub-task`
- có `Priority`, `Estimate`, `Assignee`, `Acceptance Criteria`
- hoặc xuất thành CSV để import trực tiếp vào Jira

## Epic 5 note

Epic 5 sẽ dùng hướng `query_text` -> LLM trích xuất filter -> query DB. Khi làm các task liên quan đến LLM về sau, hãy nhớ nối tiếp từ contract search/filter của Epic 5 thay vì tạo một luồng search riêng.
