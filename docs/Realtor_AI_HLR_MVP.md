# Realtor AI Copilot - HLR MVP Clean

## 1. Tầm nhìn sản phẩm

Realtor AI Copilot là một nền tảng hỗ trợ môi giới bất động sản với 3 giá trị cốt lõi:

- Tìm kiếm bất động sản nhanh và đúng hơn
- Quản lý khách hàng và lịch sử tư vấn tốt hơn
- Hỗ trợ broker ra quyết định bằng AI và dữ liệu giá

## 2. Mục tiêu MVP

MVP chỉ tập trung vào những chức năng đủ để:

- Cho broker tìm listing bằng cả bộ lọc và ngôn ngữ tự nhiên
- Lưu khách hàng, nhu cầu và lịch sử tương tác
- Gợi ý listing phù hợp dựa trên dữ liệu thực tế
- Quản lý dữ liệu tập trung cho một sàn duy nhất

## 3. Người dùng chính

- Broker: người sử dụng chính để tìm nhà, tư vấn và quản lý khách
- Super Admin / Tenant Admin: quản lý dữ liệu, user, role và cấu hình vận hành trong cùng một hệ thống

## 4. Phạm vi MVP

### 4.1 AI Search

Broker nhập truy vấn như “3 tỷ ở Thủ Đức gần trường học” và hệ thống trả về listing phù hợp.

**Ý tưởng triển khai**

- Parse truy vấn thành filter có cấu trúc và ý định tìm kiếm
- Kết hợp search theo điều kiện với search ngữ nghĩa
- Xếp hạng kết quả theo mức khớp nhu cầu, giá và vị trí

### 4.2 Quản lý khách hàng (Broker quản lý khách hàng)

Lưu hồ sơ khách để broker dùng cho tư vấn và theo dõi chăm sóc.

**Chức năng quản lý gồm**

- Tạo, sửa, xoá hồ sơ khách hàng
- Lưu thông tin liên hệ của khách
- Lưu ngân sách, khu vực quan tâm, loại BĐS, mục tiêu mua/thuê
- Lưu trạng thái khách: mới, đang chăm sóc, đang xem, đã hẹn, đã chốt, đã huỷ
- Lưu lịch sử trao đổi và lịch sử tương tác
- Lưu listing đã gửi cho khách
- Lưu ghi chú nội bộ của broker
- Lưu nhu cầu / preference để AI dùng làm ngữ cảnh tư vấn

**Ý tưởng triển khai**

- Mỗi broker có danh sách khách riêng
- Mỗi khách có một hồ sơ nghiệp vụ riêng để AI đọc làm context
- Tạo nhãn nhu cầu để tái sử dụng cho gợi ý sau này

### 4.3 Quản lý listing

Lưu và vận hành nguồn hàng bất động sản để phục vụ tìm kiếm và tư vấn.

**Chức năng quản lý gồm**

- Tạo, sửa, xoá listing
- Import/export listing từ file hoặc nguồn dữ liệu ngoài
- Lưu thông tin giá, diện tích, địa chỉ, loại BĐS, mô tả
- Lưu ảnh, media và tài liệu liên quan
- Gắn trạng thái listing: draft, active, inactive, sold, rented
- Gắn tag, khu vực, dự án, tiện ích, đặc tính nổi bật
- Theo dõi listing nào đang được broker sử dụng nhiều

**Ý tưởng triển khai**

- Tách listing data thành structured field và unstructured description
- Cho phép search index đồng bộ từ listing gốc
- Dùng listing làm đầu vào chính cho AI search và recommendation

### 4.4 Quản lý môi giới

Quản lý tài khoản và hồ sơ nghiệp vụ của các broker trong hệ thống.

**Chức năng quản lý gồm**

- Tạo, khoá, mở tài khoản broker
- Phân quyền theo role và permission
- Lưu hồ sơ broker: tên, liên hệ, trạng thái hoạt động, vai trò
- Theo dõi hiệu suất cơ bản: số search, số khách, số listing đã gửi
- Quản lý trạng thái làm việc: active, inactive, pending

**Ý tưởng triển khai**

- Broker là user chính của hệ thống
- Super Admin / Tenant Admin có thể quản lý broker trong hệ thống
- Dữ liệu hiệu suất dùng cho dashboard và thống kê
- Quyền truy cập dựa trên RBAC kết hợp tenant isolation và ownership guard

### 4.5 Conversation / Chat có ngữ cảnh

Broker có thể hỏi tiếp kiểu hội thoại mà không phải nhập lại toàn bộ điều kiện.

**Ý tưởng triển khai**

- Lưu lịch sử chat vào Postgres để không mất ngữ cảnh khi refresh hay restart.
- Tạo summary hội thoại theo cụm khoảng **5 lượt chat (turns)** (5 câu hỏi của user + 5 phản hồi của assistant), không tóm tắt mỗi câu. Sau khi tóm tắt xong thì di chuyển cursor/checkpoint và chỉ đếm số tin nhắn mới để tóm tắt tiếp.
- Sử dụng LangGraph làm hạt nhân điều phối (Orchestrator), quản lý các node/state chuyển tiếp: nhận input -> phân loại ý định (intent) -> tải thông tin ngữ cảnh (Client Profile, Search Context) -> tìm kiếm memory liên quan -> LLM sinh câu trả lời -> ghi nhận audit/telemetry.
- Quản lý bộ nhớ ngắn hạn bằng `summary_text` lưu ở `ChatSession`.
- Quản lý bộ nhớ dài hạn bằng **Mem0 Service** tích hợp với **Qdrant Vector Database**.
- Khi assistant phản hồi xong, một tiến trình chạy ngầm (background thread) sẽ tự động kích hoạt để:
  - Trích xuất và cập nhật các facts đáng nhớ (sở thích, khu vực quan tâm, tầm giá, loại hình BĐS) vào Mem0/Qdrant với tham số `infer=True` để tránh tạo mới trùng lặp và tự động cập nhật/xóa các thông tin cũ đã thay đổi.
  - Cập nhật rolling summary nếu vượt quá ngưỡng 5 lượt chat chưa tóm tắt.
- Khi user gửi câu hỏi, hệ thống sẽ tự động truy vấn tìm kiếm memories liên quan từ Qdrant theo scope `session_id` + `client_id` để đưa vào prompt context.

### 4.6 Price Intelligence

So sánh giá listing với mặt bằng khu vực để gợi ý có hợp lý hay không.

**Ý tưởng triển khai**

- Tính giá/m² theo khu vực
- Tính median/average theo loại BĐS
- Trả về nhận định đơn giản: rẻ, hợp lý, cao hơn mặt bằng

### 4.7 Realtime Chat cơ bản

Gửi listing, trao đổi nhanh giữa broker và client.

**Ý tưởng triển khai**

- WebSocket hoặc realtime channel
- Lưu message tối thiểu cho lịch sử trao đổi

### 4.8 Super Admin / Tenant Admin Dashboard

Super Admin / Tenant Admin xem được số lượng search, listing nổi bật và hoạt động broker.

**Ý tưởng triển khai**

- Dashboard thống kê cho một hệ thống
- Metric cơ bản: số search, số user active, số listing active, conversion

## 5. Kiến trúc MVP

### 5.1 Các khối chính

- API backend
- Auth, RBAC và tenant isolation
- Search engine
- Quản lý khách hàng
- Quản lý listing
- Quản lý môi giới
- Conversation module
- Analytics module
- Sync/index pipeline

### 5.2 Nguyên tắc thiết kế

- Database là nguồn dữ liệu gốc
- Search index là dữ liệu phục vụ tìm kiếm
- Tách rõ domain nghiệp vụ và hạ tầng
- Làm MVP trước, AI nâng cao sau
- Authorization của MVP dùng RBAC + tenant isolation + ownership guard, không đưa PBAC vào phạm vi triển khai đầu

## 6. Dữ liệu chính cần có

- Tenant
- User
- Role
- Permission
- Role permission
- User session
- Client
- Client note / summary
- Client preference
- Listing
- Listing media
- Listing attribute
- Listing tag
- Search query
- Chat session
- Chat message
- Price insight
- Audit / activity event
- Import / sync job

## 7. Định hướng triển khai theo giai đoạn

### Phase 1

- Auth, listing, search, CRUD cơ bản

### Phase 2

- CRM khách hàng, chat ngữ cảnh

### Phase 3

- Price intelligence, analytics, ranking cải tiến

### Phase 4

- Dashboard đầy đủ, AI agent

## 8. Kết luận

Bản MVP này đã đủ clean để bắt đầu thiết kế database, ERD, API và luồng xử lý.
Nó vẫn giữ đủ chức năng chính, nhưng tránh ôm quá nhiều kỹ thuật phức tạp ngay từ đầu.
