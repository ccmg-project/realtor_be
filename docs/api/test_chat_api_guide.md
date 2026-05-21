# Hướng dẫn test API chat (Epic 6)

Tài liệu này mô tả chi tiết các endpoint API chat hiện tại đã được triển khai đầy đủ ở Epic 6 (bao gồm AI orchestration qua LangGraph, và quản lý bộ nhớ dài hạn qua Mem0/Qdrant) và cách kiểm thử bằng Swagger hoặc curl.

## 1) Endpoint đang dùng

Các endpoint chat nằm dưới tiền tố route `/api/v1/chat`:

- **Quản lý Session:**
  - `GET /api/v1/chat/sessions` — Lấy danh sách session của broker hiện tại.
  - `POST /api/v1/chat/sessions` — Tạo một session chat mới.
  - `GET /api/v1/chat/sessions/{session_id}` — Lấy chi tiết một session.
  - `PATCH /api/v1/chat/sessions/{session_id}` — Cập nhật thông tin session (title, client_id).
  - `DELETE /api/v1/chat/sessions/{session_id}` — Xóa mềm session và xóa tất cả tin nhắn liên quan.

- **Tin nhắn & AI Orchestrator:**
  - `GET /api/v1/chat/sessions/{session_id}/messages` — Lấy danh sách lịch sử tin nhắn của session.
  - `POST /api/v1/chat/messages/ai` — Gửi câu hỏi của user và chạy orchestrator (LangGraph + Gemini) để sinh câu trả lời của AI assistant, đồng thời kích hoạt cập nhật memory/summary ngầm.

- **Quản lý Bộ nhớ (Long-term Memory):**
  - `GET /api/v1/chat/sessions/{session_id}/memories` — Lấy danh sách các memory facts dài hạn đã lưu trong Qdrant liên quan đến session và client này.
  - `DELETE /api/v1/chat/memories/{memory_id}` — Xóa một memory fact cụ thể theo ID.
  - `POST /api/v1/chat/sessions/{session_id}/reset-memory` — Reset bộ nhớ ngắn hạn của session (xóa `summary_text` và đưa cursor đếm tin nhắn về 0).

---

## 2) Luồng sử dụng đúng

1. **Khởi tạo session**: Gọi `POST /api/v1/chat/sessions` để tạo phiên trò chuyện, có thể gắn với một `client_id` (nếu tư vấn cho khách hàng cụ thể).
2. **Gửi tin nhắn & nhận phản hồi từ AI**: Gọi `POST /api/v1/chat/messages/ai` với nội dung câu hỏi. Hệ thống sẽ:
   - Lưu tin nhắn của User.
   - Chạy LangGraph để phân tích intent, truy vấn listing, lấy context và sinh phản hồi.
   - Lưu phản hồi của Assistant kèm metadata telemetry (độ trễ, prompt key, prompt version, search query id, model name...).
   - Chạy background job để trích xuất memories mới nạp vào Mem0/Qdrant và tự động tóm tắt (rolling summary) sau mỗi 5 lượt chat.
3. **Xem bộ nhớ dài hạn**: Gọi `GET /api/v1/chat/sessions/{session_id}/memories` để kiểm tra các sự thật (facts) mà AI đã ghi nhớ về khách hàng/phiên làm việc này.
4. **Quản lý memories**: Nếu AI ghi nhớ sai thông tin, broker có thể gọi `DELETE /api/v1/chat/memories/{memory_id}` để xóa thông tin đó.

---

## 3) Body mẫu để test

### Tạo session chat
`POST /api/v1/chat/sessions`
```json
{
  "title": "Tư vấn tìm nhà Quận 9 cho Anh Hoàng",
  "client_id": 1,
  "context_json": {
    "source": "broker-app"
  }
}
```

### Gửi tin nhắn chạy AI Orchestrator
`POST /api/v1/chat/messages/ai`
```json
{
  "session_id": 1,
  "content": "Tôi đang tìm một căn hộ chung cư khoảng 3 tỷ ở Thủ Đức, tối thiểu 2 phòng ngủ.",
  "message_type": "text",
  "meta_data": {
    "source": "web-interface"
  }
}
```

### Cập nhật thông tin session
`PATCH /api/v1/chat/sessions/1`
```json
{
  "title": "Tư vấn căn hộ Thủ Đức - Anh Hoàng",
  "client_id": 1
}
```

---

## 4) Test nhanh bằng Swagger

1. Mở Swagger UI tại: `http://localhost:8000/docs`
2. Đăng nhập để lấy Token (Authorize bằng Bearer token).
3. Chọn nhóm `chat` trong danh sách tag.
4. Thực hiện lần lượt:
   - Tạo session qua `POST /chat/sessions`. Lưu lại `id` của session trả về (ví dụ: `1`).
   - Gửi tin nhắn AI qua `POST /chat/messages/ai`. Kiểm tra phản hồi của AI assistant và kiểm tra trường `meta_data` trong response xem có chứa telemetry không.
   - Lấy danh sách tin nhắn qua `GET /chat/sessions/{session_id}/messages`.
   - Xem memories qua `GET /chat/sessions/{session_id}/memories` để xem các facts đã được tự động trích xuất.
   - Cập nhật session qua `PATCH /chat/sessions/{session_id}`.
   - Thử reset bộ nhớ ngắn hạn qua `POST /chat/sessions/{session_id}/reset-memory`.
   - Xóa session qua `DELETE /chat/sessions/{session_id}`.

---

## 5) Những gì nên verify khi kiểm thử

Sau khi gọi các API, kiểm tra:
- Mã HTTP phản hồi là `200` và `success` trong body là `true`.
- **Telemetry log**: Trong response của `/messages/ai`, object `meta_data` phải chứa các thông tin:
  - `broker_user_id` (ID của broker)
  - `model_name` (Ví dụ: `gemini-1.5-flash` hoặc tương tự)
  - `prompt_key` và `prompt_version` (Phiên bản prompt đã được sử dụng từ PromptManager)
  - `latency_ms` (Độ trễ tính bằng ms của request)
  - `search_query_id` (Nếu tin nhắn kích hoạt intent tìm kiếm listing)
- **Tenant Isolation & RBAC**:
  - Không thể đọc hoặc thao tác trên session thuộc về tenant khác hoặc broker khác (nếu không có role `TENANT_ADMIN`/`SUPER_ADMIN`).
  - Thử dùng token của Broker B để truy cập `session_id` của Broker A, hệ thống phải trả về lỗi `404` hoặc `403`.
- **Mem0 Qdrant Persistence**:
  - Khi gửi tin nhắn có chứa các thông tin cá nhân/sở thích (ví dụ: *"Khách hàng thích ăn cafe và ghét nhà hướng Tây"*), kiểm tra API `/memories` xem có xuất hiện thông tin dạng text tương ứng hay chưa.

---

## 6) Ví dụ lệnh curl

### Tạo session

```bash
curl -X POST "http://localhost:8000/api/v1/chat/sessions" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "title": "Tư vấn tìm nhà Quận 9 cho Anh Hoàng",
    "client_id": 1,
    "context_json": {
      "source": "broker-app"
    }
  }'
```

### Gửi tin nhắn chạy AI Orchestrator

```bash
curl -X POST "http://localhost:8000/api/v1/chat/messages/ai" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "session_id": 1,
    "content": "Khách hàng của tôi muốn tìm nhà phố tầm 4 tỷ ở Quận 9, đường lớn ô tô vào được.",
    "message_type": "text",
    "meta_data": {
      "source": "web"
    }
  }'
```

### Xem memories đã trích xuất

```bash
curl -X GET "http://localhost:8000/api/v1/chat/sessions/1/memories" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Xóa một memory fact

```bash
curl -X DELETE "http://localhost:8000/api/v1/chat/memories/<memory_uuid_from_get_memories>" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```
