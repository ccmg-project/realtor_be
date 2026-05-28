# Hướng dẫn Tích hợp Streaming Chat cho Frontend (React/Vue/VanillaJS)

Tài liệu này hướng dẫn cách kết nối và hiển thị kết quả streaming từ API `/api/v1/chat/messages/ai` theo thời gian thực (real-time) sử dụng kỹ thuật Server-Sent Events (SSE) qua giao thức HTTP POST.

---

## 1. Tổng quan về API
- **Endpoint:** `/api/v1/chat/messages/ai`
- **Method:** `POST`
- **Headers:** 
  - `Content-Type: application/json`
  - `Authorization: Bearer <TOKEN>` (Nếu yêu cầu xác thực)
- **Request Body:**
  ```json
  {
    "session_id": 123,
    "content": "Chào bạn, tôi muốn tìm mua căn hộ 2 phòng ngủ quận Bình Thạnh",
    "message_type": "text",
    "meta_data": {},
    "stream": true
  }
  ```
  *Lưu ý: Để bật chế độ streaming, bắt buộc phải truyền `"stream": true`.*

---

## 2. Định dạng luồng dữ liệu (SSE Format)
Khi bật `"stream": true`, Server sẽ phản hồi bằng Header `Content-Type: text/event-stream`. Dữ liệu sẽ được truyền dưới dạng các sự kiện (events) phân cách bởi dòng trống kép (`\n\n`).

Server cung cấp các loại sự kiện sau:

### a) Sự kiện `intent` (Nhận diện Ý định)
Gửi đi ngay khi AI phân tích xong ý định của người dùng. Giúp frontend cập nhật trạng thái UI (ví dụ: "AI đang tìm kiếm bất động sản...").
- **Định dạng:**
  ```http
  event: intent
  data: {"intent": "search", "confidence": 0.95}
  ```

### b) Sự kiện `token` (Các từ/ký tự phản hồi)
Gửi đi liên tục trong quá trình LLM sinh câu trả lời.
- **Định dạng:**
  ```http
  event: token
  data: {"text": "Chào "}
  ```

### c) Sự kiện `message` (Tin nhắn hoàn chỉnh)
Gửi đi một lần duy nhất ở cuối luồng stream sau khi tin nhắn đã được lưu thành công vào Database. Chứa thông tin cấu trúc đầy đủ của tin nhắn (ID, timestamp, metadata...).
- **Định dạng:**
  ```http
  event: message
  data: {"id": 204, "session_id": 123, "sender_type": "assistant", "message_type": "text", "content": "Chào bạn! Dưới đây là danh sách căn hộ...", "meta_data": {...}, "created_at": "2026-05-28T15:55:00Z"}
  ```

### d) Sự kiện `error` (Báo lỗi hệ thống)
Gửi đi nếu xảy ra lỗi trong quá trình streaming.
- **Định dạng:**
  ```http
  event: error
  data: {"detail": "Mô tả chi tiết lỗi phát sinh từ Server"}
  ```

---

## 3. Code mẫu tích hợp ở Frontend

Vì API sử dụng phương thức **POST** và yêu cầu header `Authorization`, chúng ta không thể sử dụng đối tượng `EventSource` mặc định của trình duyệt (chỉ hỗ trợ GET và không hỗ trợ custom headers). 

Thay vào đó, chúng ta sẽ sử dụng phương thức `fetch` cùng với API `ReadableStream` (`response.body.getReader()`).

### Code mẫu chuẩn (TypeScript / ES6)

```typescript
export interface ChatTokenPayload {
  text: string;
}

export interface ChatIntentPayload {
  intent: string;
  confidence: number;
}

export interface ChatMessageResponse {
  id: number;
  session_id: number;
  sender_type: string;
  sender_user_id: number | null;
  message_type: string;
  content: string;
  meta_data: Record<string, any>;
  created_at: string;
}

interface StreamCallbacks {
  onIntent?: (data: ChatIntentPayload) => void;
  onToken: (token: string) => void;
  onComplete?: (message: ChatMessageResponse) => void;
  onError?: (errorMsg: string) => void;
}

/**
 * Gửi tin nhắn chat và xử lý luồng phản hồi streaming
 */
export async function sendChatMessageStream(
  sessionId: number,
  content: string,
  token: string, // JWT Token
  callbacks: StreamCallbacks
) {
  try {
    const response = await fetch("http://localhost:8000/api/v1/chat/messages/ai", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: JSON.stringify({
        session_id: sessionId,
        content: content,
        stream: true
      })
    });

    if (!response.ok) {
      const errBody = await response.json().catch(() => ({}));
      throw new Error(errBody.message || `Lỗi kết nối API: ${response.status}`);
    }

    if (!response.body) {
      throw new Error("Trình duyệt hoặc phản hồi không hỗ trợ ReadableStream.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      // Giải mã chunk dữ liệu nhị phân thành chuỗi
      buffer += decoder.decode(value, { stream: true });

      // Phân tách các phần tử theo định dạng chuẩn SSE (\n\n)
      const parts = buffer.split("\n\n");
      
      // Giữ lại phần dư thừa chưa hoàn chỉnh ở cuối
      buffer = parts.pop() || "";

      for (const part of parts) {
        if (!part.trim()) continue;

        // Phân tích các dòng trong block sự kiện
        const lines = part.split("\n");
        let eventName = "";
        let dataContent = "";

        for (const line of lines) {
          if (line.startsWith("event: ")) {
            eventName = line.slice(7).trim();
          } else if (line.startsWith("data: ")) {
            dataContent = line.slice(6).trim();
          }
        }

        // Kích hoạt callback tương ứng với từng sự kiện
        if (dataContent) {
          try {
            const parsedData = JSON.parse(dataContent);

            switch (eventName) {
              case "intent":
                if (callbacks.onIntent) callbacks.onIntent(parsedData);
                break;
              case "token":
                callbacks.onToken(parsedData.text);
                break;
              case "message":
                if (callbacks.onComplete) callbacks.onComplete(parsedData);
                break;
              case "error":
                if (callbacks.onError) callbacks.onError(parsedData.detail);
                break;
            }
          } catch (jsonErr) {
            console.error("Lỗi parse JSON trong stream chunk:", jsonErr, dataContent);
          }
        }
      }
    }
  } catch (error: any) {
    if (callbacks.onError) {
      callbacks.onError(error.message || "Lỗi không xác định khi kết nối stream");
    }
  }
}
```

---

## 4. Gợi ý thiết kế Trải nghiệm Người dùng (UX/UI)

1. **Trạng thái Gửi Tin Nhắn:**
   - Khi Broker nhấn nút gửi tin nhắn, thêm ngay một bong bóng tin nhắn của Broker vào khung chat.
   - Thêm một tin nhắn của AI với trạng thái chờ (`loading`/`typing`).

2. **Xử lý Ý định (Intent Classification):**
   - Khi nhận được sự kiện `intent`, bạn có thể hiển thị trạng thái động của trợ lý AI để tăng tính chuyên nghiệp:
     - `search` / `price_check`: Hiển thị "AI đang tìm kiếm quỹ căn hộ phù hợp..." hoặc "AI đang quét dữ liệu thị trường...".
     - `client_info`: Hiển thị "AI đang cập nhật thông tin nhu cầu khách hàng...".

3. **Cập nhật Bong Bóng Tin Nhắn AI (Token Streaming):**
   - Khi nhận được sự kiện `token`, bắt đầu nối (append) văn bản nhận được vào tin nhắn AI đang chờ.
   - Ẩn trạng thái loading ban đầu khi token đầu tiên hiển thị.
   - Sử dụng hiệu ứng chuyển động mượt hoặc cuộn tự động (auto-scroll) xuống dưới khi tin nhắn dài ra.

4. **Đồng bộ Dữ liệu Cuối Cùng (Complete Message):**
   - Khi nhận sự kiện `message`, thay thế toàn bộ dữ liệu tin nhắn tạm thời đang stream bằng đối tượng tin nhắn hoàn chỉnh từ server (chứa ID chính thức trong cơ sở dữ liệu để phục vụ việc lưu trữ cục bộ, thao tác sửa/xóa, và hiển thị chính xác các trường dữ liệu meta_data đính kèm).
