# Jira Plan chi tiết — Epic 7: Jobs, sync & background processing

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 7, theo hướng đủ chi tiết để team có thể bắt đầu triển khai các tác vụ xử lý nền (background jobs) và đồng bộ dữ liệu (sync) ngay. Mình đã rà soát codebase và xác nhận Epic 7 hiện tại chưa được implement (chưa có model, service hay background schema nào).

**Nguồn tham chiếu chính:**
- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/jira/realtor_ai_epic3_detailed_plan.md` (Listings)
- `docs/database/schema.sql`

**Nguyên tắc cho Epic 7:**
- Tập trung vào MVP: Chọn công cụ background job đơn giản, dễ vận hành (như `BackgroundTasks` tích hợp sẵn của FastAPI, hoặc ARQ/Celery nếu dự án có sẵn Redis). Ưu tiên sự đơn giản thay vì over-engineering lúc đầu.
- Quản lý trạng thái job: Bổ sung model `Job` vào cơ sở dữ liệu để theo dõi trạng thái, lỗi và lịch sử (pending, running, completed, failed).
- Đảm bảo tính toàn vẹn: Các job import/sync cần được thiết kế theo hướng idempotent (chạy nhiều lần không sinh ra dữ liệu rác) và tuyệt đối tôn trọng tenant isolation.
- Khả năng mở rộng: Cấu trúc framework service sao cho sau này dễ thêm các job loại khác.

**Checklist tổng Epic 7:**
- [ ] TASK 7.1 — Tạo framework cho background jobs
- [ ] TASK 7.2 — Implement import/sync job cho dữ liệu đầu vào
- [ ] TASK 7.3 — Bổ sung monitoring cho job

---

## Epic 7 — Jobs, sync & background processing

### Epic goal
Chuẩn bị lớp nền cho các tác vụ xử lý nền cần thiết trong MVP, bao gồm import/sync listings và các tác vụ có thể tốn thời gian không thể chạy đồng bộ chặn HTTP request.

### Definition of done
Epic 7 được xem là hoàn tất khi:
- Cấu trúc framework cho background job được thiết lập xong ở tầng source code.
- Có bảng `jobs` trong DB và model ORM tương ứng để theo dõi trạng thái công việc.
- Có job mẫu (import/sync listings) hoạt động thực tế.
- Các job tuân thủ phân quyền và tenant isolation giống như API.
- Có endpoint cơ bản để quản lý, theo dõi trạng thái và lấy log của job.

---

## TASK 7.1 — Tạo framework cho background jobs

### Mục tiêu
Thiết lập bộ khung để chạy job nền, quản lý vòng đời và lưu trạng thái của chúng.

### Phạm vi công việc
- Chọn công nghệ: Chốt sử dụng `FastAPI BackgroundTasks` (cho tác vụ cực ngắn) hoặc `ARQ`/`Celery` + Redis (cho tác vụ dài và cần retry).
- Thiết kế Database Schema:
  - Cập nhật `schema.sql` bổ sung bảng `jobs`.
  - Tạo ORM model `app/models/job.py`.
  - Các field tối thiểu: `id`, `tenant_id`, `job_type`, `status` (pending, running, success, failed), `payload_json`, `result_json`, `error_message`, `created_at`, `started_at`, `completed_at`.
- Xây dựng Job Service & Repository:
  - `app/repositories/job_repository.py`: Chứa `JobDatabaseService` để create, update status, list.
  - `app/services/job.py`: Chứa logic điều phối (enqueue job, handle fail/retry).

### Output mong đợi
- Framework background processing sẵn sàng.
- Interface rõ ràng để enqueue mọi loại công việc từ router.

### Checklist theo dõi
- [ ] Chọn công cụ chạy background job
- [ ] Cập nhật `schema.sql` thêm bảng `jobs`
- [ ] Tạo model `app/models/job.py`
- [ ] Tạo `JobDatabaseService` trong repository
- [ ] Xây dựng helper enqueue và job wrapper để tự động catch exception

---

## TASK 7.2 — Implement import/sync job cho dữ liệu đầu vào

### Mục tiêu
Xây dựng luồng thực tế đầu tiên sử dụng framework job: import hoặc sync dữ liệu listings từ bên ngoài.

### Phạm vi công việc
- Phân tích schema đầu vào: Chuẩn bị một luồng import file (CSV/JSON) hoặc mock API đồng bộ từ hệ thống thứ 3.
- Xây dựng parser:
  - Map dữ liệu từ nguồn ngoài vào chuẩn model `Listing`.
- Xây dựng Job Worker Logic:
  - Nhận `job_id`, `tenant_id`, thông tin file/API.
  - Chạy vòng lặp xử lý, dùng `ListingDatabaseService` để thêm/sửa listings.
  - Tích hợp logic upsert (idempotent) để không sinh duplicate data.
  - Update progress và status vào `JobDatabaseService` thường xuyên.
- Xử lý lỗi một phần (Partial Failure):
  - Dòng nào lỗi thì ghi log vào `result_json`, các dòng khác vẫn được lưu.

### Output mong đợi
- Tính năng import listing chạy nền mượt mà.
- User/Broker không bị block khi upload hàng trăm listings.

### Checklist theo dõi
- [ ] Viết parser mapper cho source -> `Listing`
- [ ] Tạo hàm worker xử lý import listings
- [ ] Cập nhật DB lưu các listing hợp lệ (hỗ trợ bulk / upsert)
- [ ] Cập nhật tiến trình (progress) và error trace về record Job
- [ ] Test thử data mẫu

---

## TASK 7.3 — Bổ sung monitoring cho job

### Mục tiêu
Cung cấp API để admin hoặc user theo dõi tiến độ, trạng thái và lỗi của job, phục vụ vận hành.

### Phạm vi công việc
- Xây dựng API Endpoint (`app/api/routers/job.py`):
  - `GET /jobs`: Liệt kê các job thuộc tenant hiện tại (kèm phân trang, filter trạng thái).
  - `GET /jobs/{job_id}`: Xem chi tiết trạng thái, payload và error_message của một job.
- Phân quyền & Tenant Isolation:
  - Gắn dependency rbac và tenant cho router.
  - User chỉ có thể query những job do họ khởi tạo hoặc thuộc phạm vi tenant của họ tùy policy.

### Output mong đợi
- Endpoint cung cấp đủ dữ liệu cho UI hiển thị danh sách tiến trình nền.
- Có thể trace được chính xác job nào fail vì lỗi gì mà không cần vào server đọc file log.

### Checklist theo dõi
- [ ] Tạo router `app/api/routers/job.py`
- [ ] Thiết kế schema response cho job list / detail (`app/schemas/job.py`)
- [ ] Implement `GET /jobs` với filter status
- [ ] Implement `GET /jobs/{job_id}`
- [ ] Gắn strict tenant isolation cho mọi query
- [ ] Thêm test nội bộ cho API job

---

## Recommended implementation order

### Phase A — Core Framework
1. TASK 7.1 — Tạo framework cho background jobs

### Phase B — Real-world Use Case
2. TASK 7.2 — Implement import/sync job cho dữ liệu đầu vào

### Phase C — Visibility
3. TASK 7.3 — Bổ sung monitoring cho job

---

## Definition of ready cho Epic 8
Epic 8 chỉ nên bắt đầu khi:
- Framework chạy nền có thể xử lý mượt mà task import dữ liệu mà không ảnh hưởng luồng HTTP API chính.
- Bất kỳ job nào crash/fail đều được lưu error_message vào cơ sở dữ liệu và có thể query được qua API.
- Dữ liệu listing có thể được bulk-import sẵn sàng để phục vụ tìm kiếm và chat.

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — Job framework foundation
- Thiết kế table và schema `jobs`
- Setup thư viện chạy background (VD: BackgroundTasks)
- Xây dựng Repository quản lý state

### Story 2 — Listing import worker
- Xây dựng logic mapping dữ liệu
- Code hàm worker chạy bulk-insert/upsert
- Trace status và update progress

### Story 3 — Job monitoring API
- Setup REST router cho `jobs`
- Áp dụng auth và tenant guards
- Schema response
