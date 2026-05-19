# Hướng dẫn test API chat

Tài liệu này mô tả đúng những gì hiện tại API chat đang hỗ trợ ở Task 6.1 và cách test bằng Swagger hoặc curl.

## 1) Endpoint đang dùng

Chat hiện có các endpoint chính:

- `GET /api/v1/chat/sessions`
- `POST /api/v1/chat/sessions`
- `GET /api/v1/chat/sessions/{session_id}`
- `POST /api/v1/chat/messages`

## 2) Luồng sử dụng đúng

MVP chat hiện đi theo luồng sau:

1. Tạo session chat mới
2. Lưu message của user vào session
3. Đọc lại session và message history
4. Dùng `summary_text` / `context_json` làm nền cho các task sau

Lưu ý:

- Endpoint `/chat/messages` hiện chỉ append message vào session hiện có
- Nếu session không thuộc tenant hoặc không thuộc broker được phép, API sẽ trả lỗi theo RBAC/tenant guard
- `summary_text` và `context_json` đã được chuẩn bị trong schema `chat_sessions`

## 3) Body mẫu để test

### Tạo session chat

```json
{
  "title": "Chat với khách A",
  "client_id": 123,
  "context_json": {
    "intent": "buy",
    "source": "swagger-test"
  }
}
```

### Thêm message vào session

```json
{
  "session_id": 1,
  "content": "Chào anh, em muốn tìm nhà ở Thủ Đức",
  "message_type": "text",
  "meta_data": {
    "source": "swagger-test"
  }
}
```

## 4) Test nhanh bằng Swagger

1. Mở Swagger UI của backend, thường là `http://localhost:8000/docs`
2. Chọn nhóm `chat`
3. Test theo thứ tự:
   - `POST /api/v1/chat/sessions`
   - `GET /api/v1/chat/sessions`
   - `GET /api/v1/chat/sessions/{session_id}`
   - `GET /api/v1/chat/sessions/{session_id}/messages`
   - `POST /api/v1/chat/messages`
4. Dán body mẫu ở trên
5. Bấm `Execute`
6. Kiểm tra response `success = true`

## 5) Những gì nên verify khi test

Sau khi gọi API, kiểm tra:

- response status là `200`
- `success` là `true`
- session mới có `tenant_id` và `broker_user_id` đúng
- message mới có `session_id`, `sender_type`, `content` đúng
- list session chỉ trả dữ liệu trong tenant hiện tại
- list messages trả đúng thứ tự dữ liệu gần nhất

## 6) Ví dụ curl

### Tạo session

```bash
curl -X POST "http://localhost:8000/api/v1/chat/sessions" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "title": "Chat với khách A",
    "client_id": 123,
    "context_json": {
      "intent": "buy",
      "source": "swagger-test"
    }
  }'
```

### Thêm message

```bash
curl -X POST "http://localhost:8000/api/v1/chat/messages" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "session_id": 1,
    "content": "Chào anh, em muốn tìm nhà ở Thủ Đức",
    "message_type": "text",
    "meta_data": {
      "source": "swagger-test"
    }
  }'
```

## 7) Case test nên thử

### Case A — Tạo session có `client_id`

```json
{
  "title": "Session theo khách hàng",
  "client_id": 123,
  "context_json": {
    "client_summary": "Khách đang tìm nhà phố"
  }
}
```

### Case B — Tạo session không có `client_id`

```json
{
  "title": "Session chung",
  "context_json": {
    "intent": "general"
  }
}
```

### Case C — Thêm message rỗng

```json
{
  "session_id": 1,
  "content": ""
}
```

Case này phải trả `422`.

### Case D — Gọi với session không tồn tại

```json
{
  "session_id": 999999,
  "content": "Hello"
}
```

Case này phải trả lỗi `404` hoặc `403` tùy theo session thuộc tenant nào và policy hiện tại.

## 8) Tài khoản test

Dùng tài khoản đã được seed có tenant hợp lệ và permission `chat.read` / `chat.create`.

## 9) Ghi nhớ nhanh

- Danh sách session: `GET /api/v1/chat/sessions`
- Tạo session: `POST /api/v1/chat/sessions`
- Xem session: `GET /api/v1/chat/sessions/{session_id}`
- Xem messages: `GET /api/v1/chat/sessions/{session_id}/messages`
- Thêm message: `POST /api/v1/chat/messages`

Nếu bạn muốn, mình có thể viết thêm một file hướng dẫn test chat ngắn gọn dạng checklist QA, giống style tài liệu search hiện có.
