# Jira Plan chi tiết — Epic 8: Release readiness & project handoff

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 8, cung cấp hướng dẫn chi tiết để team hoàn tất việc chuẩn bị release MVP, rà soát kiến trúc, và chuẩn bị tài liệu, test plan cho giai đoạn tiếp theo.

**Nguồn tham chiếu chính:**

- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/architecture/fastapi_llm_project_structure_plan.md`
- Các tài liệu API và schema hiện có trong hệ thống
- Codebase hiện tại của dự án

**Nguyên tắc cho Epic 8:**

- Tập trung vào tính hoàn thiện của tài liệu và quy trình, không code thêm tính năng mới trừ khi là bug fix quan trọng.
- Đảm bảo codebase thực tế khớp với tài liệu kiến trúc đã đề ra.
- Test plan cần ngắn gọn, tập trung vào core flow của MVP thay vì viết test case quá chi tiết.
- Checklist handoff cần rõ ràng, chỉ ra được những technical debt hoặc risk cần giải quyết trong sprint sau.

**Checklist tổng Epic 8:**

- [x] TASK 8.1 — Đồng bộ tài liệu architecture với code skeleton
- [x] TASK 8.2 — Tạo checklist review cho sprint kế tiếp
- [x] TASK 8.3 — Chuẩn hóa test plan cho core APIs

---

## Epic 8 — Release readiness & project handoff

### Epic goal

Chốt đủ tài liệu và kiểm tra để dự án có thể bắt đầu sprint triển khai tiếp theo một cách suôn sẻ. Đảm bảo những gì team đã làm trong 2 tuần khớp với thiết kế ban đầu và sẵn sàng để handoff hoặc chuyển sang giai đoạn phát triển tính năng nâng cao.

### Definition of done

Epic 8 được xem là hoàn tất khi:

- Tài liệu kiến trúc được cập nhật phản ánh đúng cấu trúc code hiện tại.
- Checklist review cho sprint sau đã sẵn sàng, các blocker/risk được nhận diện và ghi nhận.
- Test plan cho các core API (auth, listings, clients, search, chat) đã có, đủ để dev/QA chạy manual test hoặc viết automation test.
- Tất cả các bên liên quan đồng thuận với trạng thái hiện tại của MVP.

---

## TASK 8.1 — Đồng bộ tài liệu architecture với code skeleton

### Mục tiêu

Đối chiếu tài liệu kiến trúc với cấu trúc code thực tế để đảm bảo team không lệch hướng khi implement và tạo nguồn single source of truth cho giai đoạn sau.

### Rà soát hiện trạng repo trước khi triển khai

- `docs/architecture/fastapi_llm_project_structure_plan.md` là bản thiết kế ban đầu.
- Quá trình làm Epic 1-7 có thể có những thay đổi nhỏ trong cấu trúc thư mục, cách chia module hoặc dependency injection.

### Phạm vi công việc

- Review cấu trúc thư mục hiện tại của codebase.
- Đối chiếu với `fastapi_llm_project_structure_plan.md` và các bản vẽ kiến trúc (nếu có).
- Cập nhật tài liệu nếu có sự sai lệch hợp lý (được team chốt trong quá trình làm).
- Tạo bảng mapping giữa các module trong docs và các package trong code (ví dụ: `app/models/` -> Data Models).
- Ghi chú lại những phần kiến trúc ban đầu chưa được implement (sẽ đưa vào tech debt hoặc sprint sau).

### Output mong đợi

- Tài liệu kiến trúc cập nhật sát với thực tế.
- Bảng mapping rõ ràng giữa docs và code.
- Ghi chú các phần còn thiếu.

### Acceptance criteria

- Bất kỳ dev mới vào dự án đọc docs cũng có thể map được ngay với cấu trúc code.
- Các sai lệch giữa plan ban đầu và code thực tế được giải thích rõ.

### Checklist theo dõi

- [x] Review cấu trúc thư mục `app/` hiện tại
- [x] Đối chiếu với `fastapi_llm_project_structure_plan.md`
- [x] Cập nhật docs để phản ánh đúng thực tế
- [x] Viết phần "Mapping module"
- [x] Tạo danh sách "Missing implementations / Tech debt"

### Implementation notes

- Ưu tiên cập nhật file markdown hiện có, không viết lại từ đầu.
- Ghi chú rõ lý do nếu có sự thay đổi lớn so với thiết kế ban đầu.

### Dependencies

- Hoàn thành phần lớn code của Epic 1-7.

---

## TASK 8.2 — Tạo checklist review cho sprint kế tiếp

### Mục tiêu

Chuẩn bị checklist review để chuyển từ phase khởi động (MVP 2 tuần) sang phase build feature mà không bỏ sót nền tảng quan trọng, nhận diện rõ rủi ro.

### Rà soát hiện trạng repo trước khi triển khai

- Kết thúc Epic 7, hệ thống đã có bộ khung cho hầu hết các core domain.
- Cần có cơ chế đánh giá mức độ sẵn sàng (readiness) trước khi kickoff phase mới.

### Phạm vi công việc

- Rà soát các tính năng chưa hoàn thiện trong MVP.
- Đánh giá technical debt (ví dụ: hardcode config, thiếu test, thiếu log).
- Nhận diện các risk về bảo mật, hiệu năng (đặc biệt phần LLM chat).
- Lập checklist các việc bắt buộc phải làm ở đầu sprint kế tiếp.

### Output mong đợi

- Checklist handoff.
- Danh sách blocker/risk.
- Ưu tiên cho sprint kế tiếp.

### Acceptance criteria

- Handoff checklist bao phủ được kiến trúc, bảo mật, và core feature.
- Risk matrix (nếu có) hoặc danh sách risk được ghi nhận rõ ràng.
- Đề xuất được ít nhất 3 ưu tiên cao nhất cho sprint sau.

### Checklist theo dõi

- [x] Lập danh sách technical debt từ Epic 1-7
- [x] Nhận diện risk (đặc biệt liên quan đến LLM và Data Isolation)
- [x] Tạo checklist handoff cho QA/Product
- [x] Chốt danh sách ưu tiên cho Sprint tiếp theo

### Implementation notes

- Checklist nên actionable (có thể tick được).
- Không list ra các risk viển vông, chỉ tập trung vào risk thực tế của MVP hiện tại.

### Dependencies

- Có cái nhìn tổng quan về kết quả của Epic 1-7.

---

## TASK 8.3 — Chuẩn hóa test plan cho core APIs

### Mục tiêu

Tạo test plan tối thiểu cho auth, listings, clients, search, chat để team biết cần verify gì, đảm bảo chất lượng cơ bản.

### Rà soát hiện trạng repo trước khi triển khai

- Codebase đã có các core API nhưng có thể chưa có bộ test (unit/integration test) đầy đủ.
- QA hoặc Dev cần một bản tóm tắt các test case quan trọng nhất.

### Phạm vi công việc

- Xác định các luồng nghiệp vụ chính (Happy paths).
- Xác định các luồng lỗi phổ biến (Sad paths / Edge cases) cho:
  - Authentication & RBAC (Task 2.x)
  - Listings CRUD (Task 3.x)
  - Clients CRUD (Task 4.x)
  - Search (Task 5.x)
  - Chat & LLM orchestration (Task 6.x)
- Viết thành file markdown (ví dụ: `docs/qa/core_api_test_plan.md` hoặc chung trong tài liệu Jira).

### Output mong đợi

- Danh sách test cases tối thiểu.
- Luồng verify chức năng chính.
- Dễ dùng cho QA/dev.

### Acceptance criteria

- Test plan bao phủ 100% các tính năng MVP đã define trong Jira plan.
- Mỗi module có ít nhất 1 happy path và 1 sad path.
- Test plan có thể dùng để verify manual qua Postman/Swagger.

### Checklist theo dõi

- [x] Viết test plan cho Auth & Tenant Isolation
- [x] Viết test plan cho Listings API
- [x] Viết test plan cho Clients API
- [x] Viết test plan cho Search API
- [x] Viết test plan cho Chat API (bao gồm cả test prompt/memory)
- [x] Review với team

### Implementation notes

- Không viết test case theo kiểu step-by-step quá chi tiết (như click nút A, nhập ô B), mà viết ở mức độ API contract (nhận input gì, trả output gì, state thay đổi ra sao).
- Chú ý test việc tenant isolation (User tenant A không thấy data tenant B).

### Dependencies

- Các API đã được implement hoặc đã có spec rõ ràng.

---

## Recommended implementation order

### Phase A — Code & Architecture Alignment
1. TASK 8.1 — Đồng bộ tài liệu architecture với code skeleton

### Phase B — Quality Assurance Preparation
2. TASK 8.3 — Chuẩn hóa test plan cho core APIs

### Phase C — Wrap-up & Planning
3. TASK 8.2 — Tạo checklist review cho sprint kế tiếp

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — Architecture sync
**Sub-tasks:**
- Cập nhật file kiến trúc chính
- Tạo mapping bảng module vs code

### Story 2 — Handoff & Review
**Sub-tasks:**
- List technical debt
- Tạo risk assessment document
- Tạo danh sách ưu tiên sprint tới

### Story 3 — API Test Plan
**Sub-tasks:**
- Viết test plan Auth & Tenant
- Viết test plan Core Domain (Listings, Clients, Search)
- Viết test plan Chat & LLM

---

## Suggested technical boundaries for Epic 8

### Nên làm
- Tập trung vào tài liệu markdown.
- Rà soát code thực tế, đọc code hiện có.
- Giao tiếp với team để hiểu gap giữa design và implementation.

### Không nên làm
- Refactor code lớn trong Epic này (ghi nhận vào tech debt thay vì sửa ngay).
- Viết script automation test (Epic này chỉ yêu cầu test plan).
- Cập nhật những tài liệu không liên quan đến MVP 2 tuần.

---

## Definition of ready cho Sprint tiếp theo

Sprint tiếp theo (sau 2 tuần MVP) chỉ nên bắt đầu khi:
- Code đã khớp với kiến trúc.
- Biết rõ mình đang nợ tech debt gì.
- QA (hoặc Dev) biết cách test bộ API hiện tại.
- Team thống nhất được ưu tiên tiếp theo (ví dụ: thêm tool cho agent, thêm channel UI, v.v.)

---

## Notes for Jira import

Nếu muốn import sang Jira, có thể tách file này thành:

- `Epic`
- `Story`
- `Sub-task`
- `Acceptance Criteria`
- `Dependencies`
- `Implementation notes`
