# Sprint Review & Handoff Checklist (Sau MVP 2 tuần)

Tài liệu này đánh giá mức độ sẵn sàng của hệ thống sau khi hoàn thành các Epic 1-7, ghi nhận các technical debt, rủi ro (risks) và đưa ra danh sách các công việc ưu tiên (Action Items) bắt buộc cho đầu Sprint kế tiếp.

## 1. Trạng thái MVP hiện tại

Hệ thống đã có bộ khung cho hầu hết các core domain của MVP Realtor AI Copilot:
- [x] **Auth & Tenant Isolation:** Đã có hệ thống JWT, RBAC Guard, và cơ chế Tenant Isolation.
- [x] **Listings:** CRUD cơ bản, schema sẵn sàng, có cơ chế import (qua script CLI).
- [x] **Clients (CRM):** CRUD khách hàng, quản lý nhu cầu, lưu lịch sử interaction.
- [x] **Search:** Tìm kiếm bằng filter và text query cơ bản.
- [x] **Chat Orchestration & Memory:** Đã tích hợp LangGraph, Mem0, Qdrant để quản lý hội thoại có ngữ cảnh và lưu trữ bộ nhớ.

---

## 2. Technical Debt & Missing Features (Cần giải quyết)

Các tính năng và kiến trúc ban đầu chưa được hoàn thiện trong 2 tuần MVP:

- [ ] **Background Jobs Queue:** Chức năng Import/Sync hiện tại đang chạy qua CLI script (`app/cli/`). Cần tích hợp một hệ thống Queue chuẩn (như Celery, RQ hoặc BackgroundTasks của FastAPI) để xử lý bất đồng bộ trong request lifecycle.
- [ ] **Price Intelligence:** Chưa có service, thuật toán hay API chuyên dụng để phân tích giá thị trường.
- [ ] **Dashboard & Analytics:** Bảng `daily_stats` và các schema Analytics đã có nhưng chưa có endpoint và service tương ứng phục vụ UI.
- [ ] **Infrastructure Abstractions:** Thư mục `infrastructure/` hiện đang trống. Cần refactor để tách biệt rõ ràng Redis, Vector Store (Qdrant), và DB session ra khỏi logic Orchestration/Service.
- [ ] **Cấu hình (Config):** Rà soát lại việc dùng hardcode config (nếu có) trong PromptManager hoặc LLM settings, chuyển hoàn toàn sang `.env` và `core/config.py`.

---

## 3. Nhận diện Rủi ro (Risk Assessment)

### 3.1 Hiệu năng (Performance) và LLM
- **Latency của LLM:** Các luồng Chat hiện tại phải qua LangGraph và gọi LLM APIs. Khi có nhiều concurrent users, response time có thể bị chậm hoặc dính rate limit của provider.
  - *Mitigation:* Bổ sung cơ chế streaming response, caching các câu hỏi phổ biến, và giám sát timeout kĩ hơn.
- **Qdrant Vector Store:** Kích thước memory tăng dần có thể làm chậm quá trình vector search nếu không thiết lập indexing đúng.

### 3.2 Bảo mật và Dữ liệu (Security & Data Isolation)
- **Tenant Scope Bypass:** Đảm bảo 100% các repository call đều nhận và sử dụng `tenant_id`. Nếu dev quên truyền `tenant_id` trong tương lai, dữ liệu có thể bị rò rỉ chéo.
  - *Mitigation:* Cần viết thêm Unit Test hoặc Integration Test tự động kiểm tra cross-tenant access.
- **Prompt Injection:** Nguy cơ người dùng nhập input đánh lừa LLM để trích xuất thông tin hệ thống.
  - *Mitigation:* Bổ sung các guardrail prompts trong hệ thống orchestration.

---

## 4. Checklist ưu tiên cao cho đầu Sprint kế tiếp (Action Items)

Các công việc cần đưa vào Backlog và ưu tiên làm ngay khi kickoff phase tính năng:

1. [ ] **Thiết lập Background Job Worker:** Đưa các CLI scripts (import) thành background tasks có tracking status.
2. [ ] **Mở rộng Unit Test/Integration Test:** Đặc biệt là viết test plan (Task 8.3) và implement automation test cho các core API và guardrail Tenant Isolation.
3. [ ] **Implement Streaming Response cho `/chat`:** Giảm cảm giác chờ đợi của user (UX).
4. [ ] **Phát triển endpoint Dashboard:** Cung cấp API thống kê cơ bản để UI có thể hiển thị dữ liệu tổng quan.
5. [ ] **Refactor Infrastructure Layer:** Đưa các setup của Mem0, Qdrant, Redis vào chuẩn dependency injection trong `app/infrastructure/`.
