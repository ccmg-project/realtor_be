# Báo cáo Tổng hợp: Bug Reports & Đề xuất Kiến trúc

**Dự án:** Realtor CRM (Backend + Frontend)
**Ngày tổng hợp:** 27/05/2026
**Người tổng hợp:** AI Assistant

---

## Mục lục

1. [BUG-BE-001] Client Interaction Logging Silently Failing
2. [BUG-BE-002] Missing `role_code` in User API responses
3. [BUG-BE-003] Missing `update` & `soft_delete` methods in `DatabaseService`
4. [BUG-BE-004] Route Shadowing: `/import-jobs` bị đè bởi `/{listing_id}`
5. [BUG-BE-005] Chat AI: `message_type` hardcode là `"text"` — FE không render được PropertyCard
6. [BUG-BE-006] Chat AI: Qdrant Semantic Search thiếu index cho field `tenant_id`
7. [PROPOSAL-001] Kiến trúc Xử lý Lỗi Đa ngôn ngữ (i18n Error Handling)
8. [PROPOSAL-002] Chat AI: Tách biệt Qdrant ra khỏi luồng Hybrid Search
9. [PROPOSAL-003] Chat AI: Streaming Response — Trả kết quả từng phần thay vì chờ toàn bộ

---

## [BUG-BE-001] Client Interaction Logging Silently Failing

**File gốc:** `be_bug_report_client_interaction.md`
**Trạng thái:** 🟡 Tạm sửa bởi FE Dev — Chưa phản ánh chính thức với team BE

> **Lưu ý:** Đây là lỗi phía Backend. FE Dev đã tự tìm ra nguyên nhân và patch tạm thời trong quá trình tích hợp. Cần BE review và merge fix chính thức vào nhánh BE.

### Mô tả lỗi

- **Thành phần ảnh hưởng:** Tính năng ghi log tương tác khách hàng (Client CRM - Interaction Logging).
- **Triệu chứng:** Khi người dùng thêm tương tác mới (ghi chú, gọi điện...) cho khách hàng, hệ thống không báo lỗi nhưng dữ liệu **không được lưu** xuống Database (silently failing).
- **Nguyên nhân:** SQLAlchemy không nhận diện được thay đổi in-place trên cột JSON (`interaction_json`), dẫn đến bỏ qua câu lệnh `UPDATE` khi `commit()`.

### Cách khắc phục

**File:** `app/repositories/client_repository.py`

```python
from sqlalchemy.orm.attributes import flag_modified

def append_interaction(self, client: Client, event: dict) -> Client:
    client.interaction_json = interaction_json
    flag_modified(client, "interaction_json")  # Buộc SQLAlchemy đánh dấu là dirty
    self.flush()
    return client
```

---

## [BUG-BE-002] Missing `role_code` in User API responses

**File gốc:** `be_bug_report_user_role.md`
**Trạng thái:** 🟡 Tạm sửa bởi FE Dev — Chưa phản ánh chính thức với team BE

> **Lưu ý:** FE Dev đã phát hiện lỗi trong quá trình tích hợp, tự tìm cách reproduce và đề xuất patch. Cần BE review và áp dụng chính thức.

### Mô tả lỗi

- **Triệu chứng:** Frontend hiển thị 100% User là "Môi giới" (Broker) dù Database lưu đúng.
- **Nguyên nhân:** Schema `UserPublic` có thuộc tính `role_code`, nhưng SQLAlchemy model `User` không có trường này. Pydantic không map được → trả về `None` → FE dùng fallback `"BROKER"`.

### Cách khắc phục

**File 1: `app/models/user.py`** — Thêm `@property`:

```python
@property
def role_code(self) -> str | None:
    return self.role.code if self.role else None
```

**File 2: `app/repositories/user_repository.py`** — Thêm `joinedload` để eager-load bảng `roles`, tránh N+1 Query.

---

## [BUG-BE-003] Missing `update` & `soft_delete` in `DatabaseService`

**File gốc:** `be_bug_report_user_update.md`
**Trạng thái:** 🟡 Tạm sửa bởi FE Dev — Chưa phản ánh chính thức với team BE

> **Lưu ý:** FE Dev phát hiện lỗi khi test tính năng Update/Delete User. Đã tự trace vào tầng Repository và tìm ra nguyên nhân. Cần BE merge fix này vào `app/database/service.py` chính thức.

### Mô tả lỗi

- **Triệu chứng:** API `PATCH /api/v1/users/{id}` và xóa user trả về `500 Internal Server Error`.
- **Traceback:** `AttributeError: 'UserDatabaseService' object has no attribute 'update'`
- **Nguyên nhân:** Lớp cha `DatabaseService` (`app/database/service.py`) chưa implement 2 method `update()` và `soft_delete()`.

### Cách khắc phục

**File: `app/database/service.py`** — Bổ sung:

```python
def update(self, obj: Any, update_data: dict) -> Any:
    for key, value in update_data.items():
        setattr(obj, key, value)
    self.flush()
    self.refresh(obj)
    return obj

def soft_delete(self, obj: Any) -> Any:
    if hasattr(obj, "deleted_at"):
        setattr(obj, "deleted_at", self.now())
    self.flush()
    self.refresh(obj)
    return obj
```

---

## [BUG-BE-004] Route Shadowing: `/import-jobs` bị đè bởi `/{listing_id}`

**File gốc:** `fe_bug_report_import_jobs.md`
**Trạng thái:** 🟡 Tạm sửa bởi FE Dev — Chưa phản ánh chính thức với team BE

> **Lưu ý:** Lỗi xảy ra khi FE tích hợp tính năng Import Jobs. FE Dev tự trace nguyên nhân do thứ tự route trong `app/api/routers/listing.py`. Cần BE đổi thứ tự khai báo route chính thức.

### Mô tả lỗi

- **Triệu chứng:** API `GET /api/v1/listings/import-jobs` luôn trả về `422 Unprocessable Entity`.
- **Nguyên nhân:** Route động `/{listing_id}` được định nghĩa **trước** route tĩnh `/import-jobs` trong file router. FastAPI khớp `"import-jobs"` như một `listing_id` kiểu `int` → thất bại ép kiểu → 422.

### Cách khắc phục

Đảo thứ tự trong `app/api/routers/listing.py`: Đặt tất cả **route tĩnh** (`/import-jobs`, `/import-jobs/{job_id}`) **lên trên** trước các **route động** (`/{listing_id}`).

> **Bài học:** Luôn định nghĩa Static Routes trước Dynamic Routes trong FastAPI.

### Bổ sung

File Excel mẫu cho Import đã được cung cấp tại `realtor_fe/public/template.xlsx` và tích hợp vào nút "Tải file mẫu" ở giao diện Frontend.

---

## [BUG-BE-005] Chat AI: `message_type` hardcode `"text"` — FE không render được PropertyCard

**Trạng thái:** 🔴 Chưa sửa — Cần BE xử lý

### Mô tả lỗi

- **Triệu chứng:** Khi AI tìm kiếm bất động sản (intent `search`), kết quả hiển thị dạng **text thuần** (LLM tóm tắt thành văn bản có dấu `**`) thay vì render ra các thẻ `PropertyCard` trực quan kèm hành động.
- **Nguyên nhân gốc rễ:** Tại `app/services/chat.py` dòng ~94, hàm `orchestrate_message` hardcode `"message_type": "text"` cho **mọi** response của AI, bất kể intent là gì:

```python
# app/services/chat.py (hiện tại)
assistant_message = self.db.create({
    "sender_type": "assistant",
    "message_type": "text",              # ← Hardcode, không bao giờ "tool_call"
    "content": response_state.response_text,  # ← Chỉ là text tóm tắt từ LLM
    "meta_data": response_state.trace_meta,
})
```

- Thêm vào đó, `response_state.response_text` chỉ chứa **câu văn tóm tắt** của LLM (ví dụ: *"Dưới đây là danh sách BĐS..."*), không phải raw JSON array BĐS.

### Hợp đồng FE đang kỳ vọng (FE Contract)

Frontend (`chat.tsx`) đã xây sẵn logic xử lý theo điều kiện:

```typescript
// chat.tsx — logic hiện tại của FE
if (m.message_type === "tool_call") {
  const properties = JSON.parse(m.content)   // Kỳ vọng content là JSON array
  // → Render PropertyCarousel với từng PropertyCard
} else {
  // Render text bình thường
}
```

### Đề xuất sửa cho BE

Khi `state.intent` thuộc `["search", "price_check"]` **VÀ** `state.search_context.items` không rỗng, tạo **2 message riêng biệt** theo thứ tự:

**Message 1** — Câu dẫn của LLM:
```python
{
    "sender_type": "assistant",
    "message_type": "text",
    "content": response_state.response_text,  # Câu văn giới thiệu
    "meta_data": response_state.trace_meta,
}
```

**Message 2** — Danh sách BĐS để FE render Card:
```python
import json
{
    "sender_type": "assistant",
    "message_type": "tool_call",
    "content": json.dumps(
        state.search_context["items"],    # Raw list BĐS từ search_context
        ensure_ascii=False
    ),
    "meta_data": {
        "search_query_id": state.search_context.get("query_id"),
        "intent": state.intent,
    },
}
```

> **Lưu ý quan trọng:** `search_context["items"]` phải chứa đủ các trường mà `PropertyCardProps` cần: `id`, `title`, `price`, `area`, `address`, `property_type`, `listing_type`, `status`, `images`... Cần BE xác nhận schema `SearchResultItem` có đủ các trường này không.

---

## [BUG-BE-006] Chat AI: Qdrant Semantic Search thiếu index cho `tenant_id`

**Trạng thái:** 🔴 Chưa sửa — Cần BE xử lý

### Mô tả lỗi

- **Triệu chứng:** Log BE xuất hiện warning trong mọi lần tìm kiếm:
  ```
  [SearchService] Qdrant semantic search failed: Bad request: Index required but not found for "tenant_id"
  ```
- **Hậu quả:** Toàn bộ phần Semantic Search bằng Qdrant bị bỏ qua, hệ thống chỉ dựa vào SQL Lexical Search.
- **Nguyên nhân:** Collection `listings_semantic` trong Qdrant chưa tạo payload index cho field `tenant_id`. Qdrant yêu cầu phải có index trước khi dùng field đó trong `filter`.

### Đề xuất sửa cho BE

Tạo payload index cho `tenant_id` trong Qdrant. Có thể thực hiện qua Qdrant REST API hoặc Python client khi khởi động app:

```python
from qdrant_client import QdrantClient
from qdrant_client.http import models as q_models

client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
client.create_payload_index(
    collection_name="listings_semantic",
    field_name="tenant_id",
    field_schema=q_models.PayloadSchemaType.INTEGER,
)
```

---

## [PROPOSAL-001] Kiến trúc Xử lý Lỗi Đa ngôn ngữ (i18n Error Handling)

**File gốc:** `be_i18n_error_handling_proposal.md`
**Trạng thái:** 💬 Đề xuất — Chờ team quyết định

### Vấn đề

Backend đang hardcode thông báo lỗi bằng tiếng Việt. Khi FE chuyển ngôn ngữ sang tiếng Anh, UI sẽ bị lẫn lộn: nút/tiêu đề tiếng Anh, toast lỗi tiếng Việt.

### Hai hướng giải quyết

| Tiêu chí | Hướng 1: BE tự dịch (Accept-Language header) | Hướng 2: Error Code (Enterprise Standard) |
|---|---|---|
| **Effort** | Nhanh (1-2 ngày) | Lâu (3-5 ngày) |
| **Tính đúng đắn** | Trung bình — BE gánh logic UI | Cao — phân tách tuyệt đối |
| **Bảo trì** | Khó — phải deploy BE khi sửa chữ | Dễ — FE tự quản lý ngôn ngữ |
| **Phù hợp** | MVP/Demo gấp | Dự án dài hạn, portfolio |

### Khuyến nghị

- **Ngắn hạn (DATN demo):** Giữ nguyên, hoặc chọn Hướng 1 nếu cần tiếng Anh gấp.
- **Dài hạn:** Refactor theo Hướng 2 với `error_code` chuẩn.

---

## [PROPOSAL-002] Chat AI: Tách biệt Qdrant ra khỏi luồng Hybrid Search

**Trạng thái:** 💬 Đề xuất kiến trúc quan trọng

### Vấn đề kiến trúc hiện tại

Hệ thống hiện đang chạy **Hybrid Search** (SQL + Qdrant song song) trong cùng một luồng tìm kiếm. **Tuy nhiên, đây là kiến trúc không nhất quán** vì:

- **Postgres (SQL)** chứa dữ liệu gốc, là nguồn của sự thật (Source of Truth). Broker tạo/sửa BĐS ở đây.
- **Qdrant** chứa các vector embedding của BĐS. Dữ liệu này cần được **đồng bộ từ Postgres** sang Qdrant (thường qua background job hoặc event hook).
- **Vấn đề mấu chốt:** Nếu quá trình đồng bộ sang Qdrant bị trễ hoặc lỗi, kết quả semantic search sẽ trả về **BĐS không tồn tại** hoặc **đã bị xóa** ở Postgres. Ngược lại, BĐS mới tạo chưa được index vào Qdrant sẽ **không xuất hiện** trong kết quả semantic.

### Đề xuất

1. **Đảm bảo đồng bộ Qdrant → Postgres:** Khi `search_service` fetch BĐS từ Qdrant về, **bắt buộc phải join/filter lại với Postgres** (đã làm nhưng cần kiểm tra các edge case xóa mềm).
2. **Thêm background job đồng bộ:** Mỗi khi BĐS được tạo/cập nhật/xóa ở Postgres, trigger re-index vector vào Qdrant (dùng Celery hoặc FastAPI Background Tasks).
3. **Xử lý graceful degradation:** Nếu Qdrant không available (như lỗi index `tenant_id` hiện tại), hệ thống vẫn tiếp tục dùng SQL lexical search thay vì crash — cơ chế `try/except` hiện có đang làm đúng, nhưng cần có alert/monitoring.

---

## [PROPOSAL-003] Chat AI: Streaming Response — Trả kết quả từng phần thay vì chờ toàn bộ

**Trạng thái:** 🔴 Chưa implement — Yêu cầu thay đổi kiến trúc cả BE lẫn FE

### Vấn đề hiện tại

Endpoint `/api/v1/chat/messages/ai` hiện là một **synchronous blocking request**. Toàn bộ pipeline AI (load session → classify intent → search → LLM generate) phải hoàn tất 100% trước khi BE trả về bất kỳ byte nào cho FE.

- **Thời gian thực tế đo được:** ~28 giây cho 1 request tìm kiếm BĐS.
- **Hậu quả UX:** Người dùng nhìn màn hình trống/loading suốt 28 giây mà không có phản hồi nào.
- **FE workaround hiện tại:** Tăng timeout Axios lên 120 giây — đây chỉ là giải pháp tạm, không giải quyết vấn đề trải nghiệm người dùng.

### Kiến trúc đề xuất: Server-Sent Events (SSE)

SSE là phương pháp phù hợp nhất cho luồng Chat AI vì:
- Đơn giản hơn WebSocket (chỉ cần một chiều: server → client)
- Native HTTP, không cần giao thức mới
- FastAPI hỗ trợ sẵn qua `StreamingResponse`

#### Thay đổi cần thiết ở BE (`app/api/routers/chat.py`)

Đổi endpoint từ `def` → `async def` và trả về `StreamingResponse` với `media_type="text/event-stream"`:

```python
from fastapi.responses import StreamingResponse
import json

@chat_router.post("/messages/ai/stream")
async def stream_chat_message_ai(
    payload: ChatMessageCreate,
    current_user: User = Depends(permission_guard("chat", "create")),
    service: ChatService = Depends(get_chat_service),
):
    async def event_generator():
        # Bước 1: Gửi ngay event "typing" để FE biết AI đang xử lý
        yield f"data: {json.dumps({'type': 'status', 'status': 'thinking'})}\n\n"

        # Bước 2: Chạy orchestration (có thể refactor từng node thành async)
        result = await service.orchestrate_message_async(current_user, payload)

        # Bước 3: Nếu có search results, stream PropertyCard trước
        if result.search_items:
            yield f"data: {json.dumps({'type': 'tool_call', 'content': result.search_items})}\n\n"

        # Bước 4: Stream từng token của LLM response (nếu LLM hỗ trợ streaming)
        async for token in result.response_stream:
            yield f"data: {json.dumps({'type': 'text_delta', 'delta': token})}\n\n"

        # Bước 5: Kết thúc stream
        yield f"data: {json.dumps({'type': 'done', 'message_id': result.message_id})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

#### Thay đổi cần thiết ở FE (`chat.service.ts` + `chat.tsx`)

FE phải dùng `EventSource` hoặc `fetch` với `ReadableStream` thay cho Axios:

```typescript
// Không thể dùng axios cho SSE — phải dùng fetch API native
const response = await fetch('/api/v1/chat/messages/ai/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(payload),
  credentials: 'include',
})

const reader = response.body!.getReader()
const decoder = new TextDecoder()

while (true) {
  const { done, value } = await reader.read()
  if (done) break

  const lines = decoder.decode(value).split('\n')
  for (const line of lines) {
    if (!line.startsWith('data: ')) continue
    const event = JSON.parse(line.slice(6)) as ChatStreamEvent

    if (event.type === 'text_delta') {
      // Append delta vào tin nhắn đang hiển thị
    } else if (event.type === 'tool_call') {
      // Render PropertyCarousel ngay lập tức
    } else if (event.type === 'done') {
      // Kết thúc, invalidate React Query cache
    }
  }
}
```

### Protocol sự kiện SSE (Event Contract FE ↔ BE)

| `type` | Mô tả | Payload |
|---|---|---|
| `status` | Thông báo trạng thái AI | `{ status: "thinking" \| "searching" }` |
| `tool_call` | Danh sách BĐS tìm được | `{ content: SearchResultItem[] }` |
| `text_delta` | Một đoạn nhỏ của câu trả lời LLM | `{ delta: string }` |
| `done` | Kết thúc stream, lưu vào DB xong | `{ message_id: number }` |
| `error` | Lỗi xảy ra trong quá trình stream | `{ message: string }` |

### Mức độ ưu tiên & Phụ thuộc

- **Phụ thuộc:** Cần giải quyết [BUG-BE-005] (PropertyCard format) trước, sau đó mới implement streaming để không phải refactor 2 lần.
- **Phụ thuộc thêm:** LLM Provider (Google Gemini) phải hỗ trợ streaming token — cần kiểm tra `llm_orchestrator.py` xem `invoke_messages()` có phiên bản `stream()` không.
- **Ưu tiên:** P1 (Quan trọng về UX nhưng phức tạp về kỹ thuật)

---

*Báo cáo này được tổng hợp tự động từ các file tài liệu trong thư mục `docs/` và phân tích trực tiếp từ mã nguồn của dự án.*
