# Jira Plan chi tiết — Epic 1: Project foundation & architecture skeleton

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 1, theo hướng đủ chi tiết để team có thể bắt đầu triển khai skeleton backend ngay, không cần suy diễn thêm về phạm vi.

**Nguồn tham chiếu chính:**

- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/architecture/fastapi_llm_project_structure_plan.md`
- `docs/database/schema.sql`

**Nguyên tắc cho Epic 1:**

- Chỉ làm nền tảng cho MVP, không mở rộng sang logic nghiệp vụ của listings/clients/chat.
- Ưu tiên FastAPI native style + dependency injection.
- Router mỏng, service rõ, orchestrator tách riêng.
- Có thể code ngay sau khi hoàn thành epic này.
- Tránh over-engineering: không dựng abstraction quá sâu nếu chưa có use case thật.

**Checklist tổng Epic 1:**

- [x] TASK 1.1 — Chuẩn hóa skeleton FastAPI theo native style
- [x] TASK 1.2 — Thiết lập dependency injection và config runtime
- [x] TASK 1.3 — Thiết lập logging, healthcheck và chuẩn vận hành tối thiểu
- [x] TASK 1.4 — Khởi tạo tài liệu dev setup cho team

---

## Epic 1 — Project foundation & architecture skeleton

### Epic goal

Tạo bộ khung dự án đủ sạch, đủ chuẩn, và đủ ổn định để team bắt đầu phát triển các module MVP theo đúng flow kiến trúc đã chốt.

### Definition of done

Epic 1 được xem là hoàn tất khi:

- Dự án backend có cấu trúc thư mục chuẩn theo architecture plan.
- App FastAPI khởi động được bằng entrypoint chính.
- Có config theo môi trường và wiring dependency cơ bản.
- Có healthcheck endpoint.
- Có logging chuẩn tối thiểu.
- Có tài liệu local setup để dev mới clone project là chạy được.
- Có quy ước module boundaries rõ ràng để bắt đầu implement auth, listings, clients, search, chat.

---

## TASK 1.1 — Chuẩn hóa skeleton FastAPI theo native style

### Mục tiêu

Thiết lập skeleton source code theo đúng hướng FastAPI native style, bảo đảm team có thể thêm endpoint, service, repository, và orchestrator mà không bị lẫn trách nhiệm.

### Phạm vi công việc

- Tạo hoặc chuẩn hóa các thư mục chính:
  - `app/api/`
  - `app/api/routers/`
  - `app/core/`
  - `app/services/`
  - `app/orchestrator/`
  - `app/repositories/`
  - `app/policies/`
  - `app/infrastructure/`
  - `app/schemas/`
  - `app/utils/`
- Tạo entrypoint FastAPI chuẩn:
  - `app/main.py`
  - `app/core/lifespan.py` hoặc lifecycle tương đương
- Chuẩn hóa router versioning:
  - `api/v1`
- Chuẩn hóa pattern import và naming module
- Tạo file `__init__.py` ở các package cần thiết

### Output mong đợi

- Source tree chuẩn để bắt đầu code
- App chạy được với router trống hoặc router healthcheck
- Không còn trạng thái “mỗi file một kiểu” ở tầng foundation

### Acceptance criteria

- Có thể khởi động app bằng một lệnh duy nhất.
- Router versioned được mount đúng.
- Các package chính tồn tại và import không lỗi.
- Không đặt business logic vào router.
- Cấu trúc thư mục khớp với architecture plan đã chốt.

### Checklist theo dõi

- [x] Tạo skeleton `app/` theo FastAPI native style
- [x] Tạo entrypoint `app/main.py`
- [x] Mount router versioned `api/v1`
- [x] Tạo health endpoint `/api/v1/health`
- [x] Tạo file package `__init__.py` cần thiết
- [x] Cập nhật `requirements.txt` tối thiểu để chạy FastAPI
- [x] Tạo `README.md` tổng với lệnh chạy dự án và link Swagger

### Implementation notes

- Ưu tiên layout đơn giản, dễ đọc.
- Nếu đã có cấu trúc cũ thì chỉ refactor phần cần thiết để giảm rủi ro.
- Không tạo thêm abstraction kiểu framework riêng nếu FastAPI đã đủ.

### Dependencies

- Kiến trúc tổng thể từ `docs/architecture/fastapi_llm_project_structure_plan.md`
- Quy ước MVP từ `docs/jira/realtor_ai_2_week_jira_plan.md`

---

## TASK 1.2 — Thiết lập dependency injection và config runtime

### Mục tiêu

Xây dựng lớp config và dependency injection đủ để các module sau này dùng chung cách inject database, repository, service, tenant context, và request-scoped dependencies.

### Phạm vi công việc

- Tạo lớp config runtime theo môi trường:
  - local
  - dev
  - prod
- Chuẩn hóa biến môi trường cần thiết
- Thiết lập dependency provider cho:
  - database session / connection
  - repository
  - service
  - orchestrator
- Thiết kế request-scoped dependencies cho:
  - authenticated user
  - tenant context
  - permission/policy checks
- Có chỗ gắn dependency vào router theo FastAPI `Depends(...)`

### Output mong đợi

- Một config layer rõ ràng, có thể mở rộng
- Một DI pattern thống nhất cho toàn dự án
- Base wiring cho app lifecycle và request context

### Acceptance criteria

- Có thể đổi cấu hình bằng environment variable mà không sửa code.
- Dependency provider dùng lại được ở nhiều router.
- Có mẫu inject cho ít nhất một dependency giả lập database hoặc service.
- Không hardcode secret hoặc config nhạy cảm trong code.

### Checklist theo dõi

- [x] Tạo `Settings` theo pattern thống nhất với `ref/app/config/settings.py`
- [x] Có `get_settings()` cache được cấu hình
- [x] Có chỗ parse list config từ env/.env khi cần
- [x] Thiết lập dependency provider cơ bản cho app
- [x] Chuẩn bị hook cho user/tenant/policy dependency sau này
- [x] Tạo dependency context mẫu để cắm auth/tenant về sau

### Implementation notes

- Ưu tiên `pydantic-settings` hoặc pattern tương đương nếu dự án đã dùng Pydantic.
- Nếu chưa cần container DI phức tạp thì dùng provider functions của FastAPI trước.
- Giữ config tách khỏi business code.

### Dependencies

- Skeleton project từ TASK 1.1
- Cấu trúc env từ tài liệu architecture

---

## TASK 1.3 — Thiết lập logging, healthcheck và chuẩn vận hành tối thiểu

### Mục tiêu

Cung cấp bộ khung vận hành tối thiểu để team debug và kiểm tra trạng thái hệ thống ngay từ giai đoạn đầu.

### Phạm vi công việc

- Tạo endpoint healthcheck cơ bản:
  - `/health` hoặc endpoint tương đương
- Thiết lập structured logging:
  - log level
  - format thống nhất
  - request correlation nếu có thể
- Chuẩn bị các hook vận hành tối thiểu trong app lifecycle:
  - startup
  - shutdown
- Nếu cần, bổ sung placeholder cho metrics/tracing để sau này tích hợp observability dễ hơn

### Output mong đợi

- Endpoint healthcheck hoạt động
- Log output có format nhất quán
- App có lớp vận hành cơ bản đủ để debug môi trường dev

### Acceptance criteria

- Healthcheck trả về trạng thái rõ ràng.
- Có log cho startup/shutdown hoặc request tối thiểu.
- Không phụ thuộc vào hệ thống observability phức tạp ngay từ đầu.
- Có chỗ mở rộng sang metrics/tracing mà không phá cấu trúc hiện tại.

### Checklist theo dõi

- [x] Tạo logger dùng chung cho app
- [x] Tạo lifespan startup/shutdown cơ bản
- [x] Có healthcheck endpoint hoạt động
- [x] Có chỗ mở rộng cho metrics/tracing sau này

### Implementation notes

- Healthcheck nên kiểm tra tối thiểu app sống.
- Nếu database chưa sẵn sàng thì có thể tách healthcheck thành liveness và readiness sau, nhưng MVP có thể chỉ cần 1 endpoint đơn giản.
- Structured logging nên ưu tiên dễ đọc và dễ grep.

### Dependencies

- Config layer từ TASK 1.2
- App lifecycle từ TASK 1.1

---

## TASK 1.4 — Khởi tạo tài liệu dev setup cho team

### Mục tiêu

Giảm thời gian onboarding bằng tài liệu ngắn, rõ, và đúng thứ tự để người mới clone repo có thể chạy project ngay.

### Phạm vi công việc

- Viết hướng dẫn local setup cho backend
- Mô tả các prerequisite cần thiết:
  - Python version
  - package manager
  - database / service phụ thuộc nếu có
- Liệt kê biến môi trường cần thiết
- Mô tả cách chạy project lần đầu
- Mô tả cách kiểm tra app đã chạy đúng
- Nêu các lỗi thường gặp cơ bản nếu có

### Output mong đợi

- Tài liệu dev setup ngắn gọn nhưng đủ dùng
- Danh sách env rõ ràng
- Quy trình chạy project lần đầu rõ ràng

### Acceptance criteria

- Dev mới có thể đọc tài liệu và chạy được backend local.
- Tài liệu không quá dài, tập trung vào thứ cần để code.
- Các biến môi trường và lệnh khởi động được nêu rõ.
- Có bước verify sau khi start project.

### Checklist theo dõi

- [ ] Viết README tổng đơn giản, có lệnh chạy dự án
- [ ] Ghi link Swagger/ReDoc
- [ ] Liệt kê health endpoint
- [ ] Nêu tối thiểu các biến môi trường cần biết

### Implementation notes

- Ưu tiên tài liệu gắn trực tiếp với cấu trúc repo hiện tại.
- Nếu có `.env.example` thì tài liệu nên tham chiếu đúng file này.
- Không đưa quá nhiều nội dung future-state vào doc setup.

### Dependencies

- Hoàn tất hoặc gần hoàn tất TASK 1.1, 1.2, 1.3

---

## Recommended implementation order

### Phase A — Foundation layout

1. TASK 1.1 — Chuẩn hóa skeleton FastAPI
2. TASK 1.2 — Thiết lập dependency injection và config runtime

### Phase B — Operability

3. TASK 1.3 — Thiết lập logging, healthcheck và chuẩn vận hành tối thiểu

### Phase C — Handoff

4. TASK 1.4 — Khởi tạo tài liệu dev setup cho team

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — FastAPI skeleton chuẩn

**Sub-tasks:**

- Tạo package structure
- Tạo `main.py` và router mount
- Tạo versioned API structure
- Chuẩn hóa naming và import paths

### Story 2 — Config & dependency wiring

**Sub-tasks:**

- Tạo config class theo env
- Tạo dependency provider cho DB/service
- Gắn request context dependencies
- Chuẩn bị tenant/user dependency hooks

### Story 3 — Healthcheck & logging baseline

**Sub-tasks:**

- Tạo health endpoint
- Thiết lập logging format
- Gắn startup/shutdown hooks
- Kiểm tra app run ổn định

### Story 4 — Dev setup documentation

**Sub-tasks:**

- Viết local setup guide
- Viết env reference
- Viết runbook khởi động lần đầu
- Viết troubleshooting cơ bản

---

## Suggested technical boundaries for Epic 1

### Nên làm

- Dựng khung thư mục rõ ràng
- Chuẩn hóa dependency injection
- Có healthcheck
- Có logging tối thiểu
- Có tài liệu setup để handoff

### Không nên làm

- Implement business logic cho listings/clients/chat/search
- Viết orchestrator graph thật chi tiết ngay ở foundation
- Làm auth flow hoàn chỉnh trước khi có skeleton ổn định
- Thiết kế observability phức tạp vượt quá MVP

---

## Definition of ready for Epic 2

Epic 2 chỉ nên bắt đầu khi:

- Project skeleton chạy được
- Config và DI đã có chỗ cắm cho auth dependencies
- Có healthcheck và log baseline
- Team đọc tài liệu setup là chạy được local
- Không còn phải tranh luận về cấu trúc thư mục hoặc module boundaries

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
