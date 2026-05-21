# API & Function Inventory - Realtor AI Copilot MVP

Tài liệu này là danh sách chức năng và API cần có cho MVP.
Mục tiêu là viết theo kiểu dễ đọc, dễ hiểu, và đủ rõ để đồng đội có thể dùng ngay khi code.

Nếu một chức năng không phục vụ trực tiếp MVP thì không đưa vào đây.

---

## 1. Phạm vi của tài liệu

Tài liệu này chỉ giữ những phần sau:

- Auth / session / password reset
- User / profile / broker settings
- Role / permission cho RBAC
- Tenant guard để chặn truy cập ngoài phạm vi
- Listing CRUD
- Client CRM CRUD
- Search filter + AI search
- Chat session / message / summary / memory
- Activity log tối thiểu
- Import listing
- Dashboard tổng quan tối thiểu
- Sync listing sang search index
- File upload / media
- Healthcheck

---

## 2. Nguyên tắc đặt API

### 2.1 Cách đặt tên

- Auth dùng prefix `/auth`
- Resource chính dùng số nhiều, ví dụ: `/users`, `/listings`, `/clients`
- API thống kê nên dùng `/dashboard` hoặc `/stats`
- API search và chat nên tách riêng để dễ mở rộng sau này

### 2.2 Cách cắt scope

- Mỗi chức năng chỉ giữ endpoint thật sự cần cho MVP
- Không tạo thêm route chỉ để “đủ đẹp” nếu chưa có nhu cầu thật
- Nếu một hành vi có thể làm trong cùng một endpoint thì không tách ra quá sớm

### 2.3 Cách hiểu quyền

- Router có thể gắn `permission_guard(...)` để check RBAC
- Tenant guard và ownership check được dùng khi tài nguyên thuộc một tenant hoặc một user cụ thể
- Những rule này nên dùng lại, không copy-paste trong từng router

### 2.4 Cấu trúc Response chuẩn (BaseResponse)

Toàn bộ các API (ngoại trừ error responses) đều được bọc trong một cấu trúc JSON nhất quán để Frontend dễ dàng xử lý.

**Cấu trúc chung:**

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": { ... }
}
```

- **success**: `true` cho mọi phản hồi thành công.
- **status_code**: HTTP status code tương ứng (200, 201, ...).
- **message**: Thông báo tóm tắt (mặc định là "Success").
- **data**: Chứa dữ liệu thực tế của phản hồi. Nếu không có dữ liệu, trường này sẽ là `null`.

**Cấu trúc Error (JSONResponse):**
Khi có lỗi (4xx, 5xx), backend sẽ trả về:

```json
{
  "success": false,
  "status_code": 400,
  "message": "Mô tả lỗi chi tiết",
  "details": { ... }
}
```

---

## 3. Hệ thống auth / session / password

### 3.1 Đăng nhập, làm mới token, đăng xuất

Đây là nhóm API bắt buộc đầu tiên. Người dùng phải đăng nhập trước thì mới dùng được các API khác.

#### Chức năng

- Đăng nhập bằng email + mật khẩu
- Tạo access token và refresh token
- Làm mới access token khi hết hạn
- Đăng xuất một phiên đăng nhập
- Lấy thông tin user hiện tại để FE dựng state

#### API

- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`

#### Request / response đơn giản

- `POST /auth/login`
  - body:
    - `email`
    - `password`
  - response (BaseResponse):
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "user": { ... },
        "tokens": {
          "access_token": "...",
          "refresh_token": "...",
          "expires_in": 3600
        }
      }
    }
    ```

- `POST /auth/refresh`
  - header:
    - `X-Refresh-Token: <refresh_token>`
  - response:
    - giống login, nhưng chỉ để cấp token mới

- `POST /auth/logout`
  - header:
    - `X-Refresh-Token: <refresh_token>`
  - response:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": { "message": "logged out" }
    }
    ```

- `GET /auth/me`
  - header:
    - `Authorization: Bearer <access_token>`
  - response:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "id": 1,
        "email": "user@example.com",
        "full_name": "...",
        "tenant_id": 1,
        "role_code": "BROKER",
        "status": "active"
      }
    }
    ```

#### Schema liên quan

- `users`
- `user_sessions`

#### Role sử dụng

- `super_admin`: đăng nhập bình thường, có thể vào các màn hình quản trị hệ thống
- `tenant_admin`: đăng nhập bình thường, quản lý trong tenant của mình
- `broker`: đăng nhập bình thường, chỉ dùng dữ liệu nghiệp vụ của mình hoặc tenant mình

#### Gợi ý cho FE

- Sau login, FE lưu access token và refresh token theo chiến lược bảo mật của dự án
- FE gắn `Authorization: Bearer <access_token>` cho các API cần auth
- Khi access token hết hạn, FE gọi `/auth/refresh`
- Khi logout, FE gọi `/auth/logout` rồi xóa token local
- `GET /auth/me` nên gọi lúc app vừa mở để biết user đang là ai

---

### 3.2 Quên mật khẩu / reset mật khẩu

#### Chức năng

- User nhập email để yêu cầu đặt lại mật khẩu
- Hệ thống gửi link reset qua email
- User dùng token để đặt mật khẩu mới

#### API

- `POST /auth/forgot-password`
- `POST /auth/reset-password`

#### Request / response đơn giản

- `POST /auth/forgot-password`
  - body:
    - `email`
  - response:
    - message trung tính kiểu: “Nếu email tồn tại, hệ thống đã gửi link đặt lại mật khẩu”

- `POST /auth/reset-password`
  - body:
    - `token`
    - `new_password`
  - response:
    - message thành công khi đổi mật khẩu xong

#### Schema liên quan

- `password_reset_tokens`
- `users`
- `user_sessions` để revoke session cũ nếu cần

#### Role sử dụng

- Không cần role đặc biệt. Đây là endpoint public.

#### Gợi ý cho FE

- Màn hình quên mật khẩu chỉ cần một input email
- Link email nên trỏ về FE route như `/reset-password?token=...`
- Sau khi reset thành công, redirect người dùng về trang login

---

### 3.3 Đổi mật khẩu khi đang đăng nhập

#### Chức năng

- User đang đăng nhập đổi mật khẩu của chính mình

#### API

- `POST /auth/change-password`

#### Ghi chú

- Endpoint này chỉ dành cho user đã login
- Nên check mật khẩu cũ trước khi cho đổi
- Sau khi đổi, nên revoke session cũ nếu rule bảo mật yêu cầu

---

### 3.4 Session management

#### Chức năng

- Xem các session đang hoạt động
- Thu hồi một session cụ thể
- Thu hồi toàn bộ session của user

#### API

- `GET /users/me/sessions`
- `DELETE /users/me/sessions/{sessionId}`
- `DELETE /users/me/sessions`

---

## 4. User / Broker / Profile

### 4.1 Hồ sơ cá nhân

#### Chức năng

- Xem profile của chính mình
- Cập nhật tên, số điện thoại, avatar, broker settings

#### API

- `GET /users/me`
- `PATCH /users/me`
- `PATCH /users/me/broker-settings`

#### Schema liên quan

- `users.broker_settings`

---

### 4.2 Quản lý user trong tenant

#### Chức năng

- Xem danh sách user trong tenant
- Tạo user mới
- Cập nhật user
- Đổi trạng thái user
- Gán role cho user
- Xoá user nếu product cho phép

#### API

- `GET /users`
- `POST /users`
- `GET /users/{id}`
- `PATCH /users/{id}`
- `PATCH /users/{id}/status`
- `PATCH /users/{id}/role`
- `DELETE /users/{id}`

#### Giải thích rõ trạng thái user

Chỉ dùng 3 trạng thái sau:

- `active`:
  - user đang sử dụng được
  - có thể đăng nhập và dùng API bình thường

- `inactive`:
  - user tạm thời chưa được phép dùng hệ thống
  - thường dùng khi mới tạo nhưng chưa muốn cho đăng nhập ngay, hoặc tạm thời chưa kích hoạt
  - user ở trạng thái này không nên đăng nhập được

- `locked`:
  - user bị khoá
  - thường dùng khi có vấn đề bảo mật, ví dụ nhập sai mật khẩu quá nhiều lần, hoặc admin khoá thủ công
  - user ở trạng thái này không được đăng nhập cho tới khi được mở khoá

#### Khi nào dùng `POST /users` và khi nào đổi status?

- `POST /users` dùng để tạo user mới
- Khi tạo user mới, hệ thống phải set sẵn một trạng thái ban đầu
- Nếu team muốn cho user dùng ngay thì trạng thái ban đầu là `active`
- Nếu team muốn tạo trước rồi kích hoạt sau thì trạng thái ban đầu là `inactive`
- `locked` không phải trạng thái tạo mới thông thường, mà là trạng thái phát sinh sau khi bị khoá
- `PATCH /users/{id}/status` chỉ dùng để đổi trạng thái sau khi user đã tồn tại

#### Role sử dụng

- `super_admin`: xem/quản trị toàn hệ thống nếu product cho phép
- `tenant_admin`: quản lý user trong tenant của mình
- `broker`: thường chỉ xem/sửa hồ sơ của chính mình

#### Ghi chú

- `DELETE` có thể là soft delete bằng `deleted_at`
- Nếu business cần đơn giản, có thể không xoá thật user mà chỉ đổi trạng thái sang `inactive` hoặc `locked`

---

## 5. Role / Permission / RBAC guard

> Phần này hiện tại **chủ yếu là nền tảng guard**, chưa phải full CRUD role/permission như inventory cũ.
> Tài liệu dưới đây chỉ giữ lại các API đã thấy thật trong code.

### 5.1 API role hiện có

#### API đã có

- `GET /roles`
- `GET /roles/me`
- `GET /roles/users/{userId}`
- `GET /roles/{roleId}`

#### Chức năng thực tế hiện tại

- Xem danh sách role trong hệ thống
- Xem role của chính mình
- Xem role của một user cụ thể
- Xem chi tiết một role

#### Ghi chú cho FE

- Đây là các route role hiện có thật trong backend
- Các API CRUD role/permission đầy đủ sẽ được cập nhật sau nếu team cần

---

### 5.2 RBAC guard và tenant isolation

#### Chức năng

- Chặn user truy cập dữ liệu ngoài tenant
- Chặn user truy cập tài nguyên ngoài scope role/permission
- Kiểm tra ownership khi làm việc với resource cá nhân
- Dùng chung cho listing, client, chat, search

#### API / dependency gợi ý

- Không cần endpoint riêng cho guard
- Dùng dependency như `permission_guard(...)`, `get_tenant_context`, và các helper ownership rule
- Các endpoint nghiệp vụ sẽ gắn guard theo ngữ cảnh riêng

#### Role sử dụng

- `super_admin`: truy cập rộng hơn nếu policy cho phép
- `tenant_admin`: truy cập toàn bộ dữ liệu trong tenant của mình
- `broker`: chỉ truy cập dữ liệu được gán hoặc do mình tạo

---

### 5.3 Các API RBAC/permission còn thiếu

Các route dưới đây là backlog và **chưa thấy implement trong code hiện tại**:

- `GET /permissions`
- `POST /permissions`
- `GET /permissions/{id}`
- `PATCH /permissions/{id}`
- `DELETE /permissions/{id}`
- `POST /roles`
- `PATCH /roles/{id}`
- `DELETE /roles/{id}`
- `GET /roles/{id}/users`
- `POST /roles/{id}/users`
- `DELETE /roles/{id}/users/{userId}`
- `GET /roles/{id}/permissions`
- `POST /roles/{id}/permissions`
- `DELETE /roles/{id}/permissions/{permissionId}`
- `GET /audit-logs`
- `GET /audit-logs/{id}`

---

## 6. Listing

> Các endpoint trong nhóm này đã có trong router `app/api/routers/listing.py` và được mount dưới prefix `/listings`.
>
> FE nên ưu tiên dùng đúng các route bên dưới, vì hiện tại đây là những API thực sự có trong backend.

### 6.1 CRUD listing

#### Chức năng

- Tạo listing
- Xem danh sách listing
- Xem chi tiết listing
- Cập nhật listing
- Xoá listing mềm
- Đổi trạng thái listing

#### API đã có

- `GET /listings`
  - hỗ trợ query params từ `ListingListFilters`
  - hiện tại tài liệu cần hiểu theo kiểu filter/paginate của backend, ví dụ các nhóm tham số thường có: `q`, `status`, `min_price`, `max_price`, `min_area`, `max_area`, `property_type`, `listing_type`, `limit`, `offset`
- `POST /listings`
- `GET /listings/{listingId}`
- `PATCH /listings/{listingId}`
- `DELETE /listings/{listingId}`
- `PATCH /listings/{listingId}/status`

#### Response list để FE map

Backend đang trả theo wrapper `BaseResponse`, bên trong `data` là object phân trang:

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": {
    "items": [
      {
        "id": 1,
        "title": "Nhà phố Lê Văn Quới",
        "price": 6850000000
      }
    ],
    "total": 100,
    "limit": 10,
    "offset": 0
  }
}
```

#### Ghi chú cho FE

- `GET /listings` là endpoint chính cho màn danh sách
- `GET /listings/{listingId}` lấy chi tiết để mở drawer / detail page
- `PATCH /listings/{listingId}/status` chỉ đổi trạng thái, không dùng để cập nhật các field khác
- Tất cả endpoint listing đều nằm trong tenant context và được guard bằng RBAC ở backend

#### Role sử dụng

- `super_admin`: toàn quyền nếu scope toàn hệ thống
- `tenant_admin`: quản lý listing trong tenant
- `broker`: chỉ CRUD trên listing do mình tạo, backend sẽ tự kiểm tra ownership theo rule của service

#### Schema liên quan

- `listings`
- `activity_logs`
- `daily_stats`

### 6.2 Import listing

#### Chức năng

- Import listing từ JSON hoặc Excel
- Theo dõi job import

#### API đã có

- `POST /listings/import-json`
  - nhập body theo schema `ListingImportRequest`
- `POST /listings/import-excel`
  - upload file `multipart/form-data`
  - query params:
    - `source_type` (mặc định: `crawl`)
    - `replace_existing` (mặc định: `false`
    - `sheet_name` (tuỳ chọn)
- `GET /listings/import-jobs`
- `GET /listings/import-jobs/{jobId}`

#### Ghi chú cho FE

- Hiện backend **không** dùng route `/listings/import` nữa, mà tách rõ thành:
  - `/listings/import-json`
  - `/listings/import-excel`
- Nếu FE cần import từ file Excel, phải gửi đúng `multipart/form-data`
- Nếu FE cần import từ JSON, gửi body theo schema import tương ứng

#### Schema liên quan

- `import_jobs`

### 6.3 Các endpoint chưa thấy trong router hiện tại

Các API dưới đây **đang được inventory theo hướng tương lai**, nhưng chưa thấy implement trong router hiện tại:

- media listing: `POST /listings/{id}/media`, `GET /listings/{id}/media`, `DELETE /listings/{id}/media/{mediaId}`, `PATCH /listings/{id}/media/reorder`
- metadata listing: `PATCH /listings/{id}/tags`, `PATCH /listings/{id}/attributes`, `PATCH /listings/{id}/geo`, `PATCH /listings/{id}/source`
- analytics listing: `GET /listings/{id}/stats`, `GET /listings/popular`, `GET /listings/trending`

> FE chỉ nên tích hợp các route đã có ở trên. Các route chưa implement nên xem như backlog.

---

## 7. CRM / Client

> Nhóm này đã có router thực tế trong `app/api/routers/client.py` với prefix `/clients`.
>
> FE nên coi đây là nguồn sự thật cho phần client CRM, vì hiện tại backend chỉ expose một phần nhỏ hơn so với inventory mong muốn ban đầu.

### 7.1 CRUD client

#### Chức năng

- Tạo client
- Xem danh sách client
- Xem chi tiết client
- Cập nhật client
- Xoá client mềm
- Lọc theo trạng thái, nhu cầu, ngân sách

#### API đã có

- `GET /clients`
- `POST /clients`
- `GET /clients/{clientId}`
- `PATCH /clients/{clientId}`
- `DELETE /clients/{clientId}`

#### Response list để FE map

- `GET /clients` trả về `BaseResponse` chứa `ClientListResponse`
- `ClientListResponse` có `items`, `total`, `limit`, `offset`

#### Ghi chú cho FE

- Đây là endpoint chính cho danh sách client
- Khi mở chi tiết client, dùng `GET /clients/{clientId}`
- `DELETE /clients/{clientId}` đang là soft delete ở backend
- Các màn hình filter nên bám theo `ClientListFilters`

#### Role sử dụng

- `super_admin`: toàn quyền nếu cần
- `tenant_admin`: xem/quản lý client trong tenant
- `broker`: quản lý client của chính mình

#### Schema liên quan

- `clients`
- `activity_logs`

### 7.2 Listing đã gửi cho client

#### Chức năng

- Xem danh sách listing đã gửi cho client
- Kiểm tra một listing đã từng được gửi hay chưa
- Gắn / bỏ listing khỏi client
- Lấy client context để reuse cho search/chat

#### API đã có

- `GET /clients/{clientId}/listings`
  - query params:
    - `limit` mặc định `50`
    - `offset` mặc định `0`
- `GET /clients/{clientId}/listings/{listingId}`
  - trả về object boolean `already_sent`
- `POST /clients/{clientId}/listings/{listingId}`
  - query params:
    - `message` tuỳ chọn để lưu lời nhắn kèm listing
  - trả về `client_listing_id` và trạng thái `already_linked`
- `DELETE /clients/{clientId}/listings/{listingId}`
  - xoá quan hệ sent/shared listing khỏi client
- `GET /clients/{clientId}/context`
  - trả về `summary`, `preference_json`, `interaction_json`, `recent_listings`

#### Ví dụ response cho check đã gửi

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": {
    "already_sent": true
  }
}
```

#### Ví dụ response cho link listing

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": {
    "already_linked": true,
    "client_listing_id": 77
  }
}
```

#### Ví dụ response cho client context

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": {
    "summary": "Client summary",
    "preference_json": {
      "district": "Thu Duc"
    },
    "interaction_json": {
      "events": []
    },
    "recent_listings": []
  }
}
```

#### Ghi chú cho FE

- Đây là phần rất hữu ích khi build màn “gửi listing cho khách”
- FE có thể gọi `GET /clients/{clientId}/listings/{listingId}` để disable nút gửi lại nếu đã gửi trước đó
- Dùng `POST /clients/{clientId}/listings/{listingId}` để tạo quan hệ gửi/chia sẻ listing cho client
- Dùng `DELETE /clients/{clientId}/listings/{listingId}` để gỡ quan hệ nếu người dùng xoá nhầm
- `GET /clients/{clientId}/context` nên dùng khi search/chat cần client profile + preference + interaction + recent listings trong một lần gọi
- Danh sách listing đã gửi nên dùng `GET /clients/{clientId}/listings`

### 7.3 Các endpoint chưa thấy trong router hiện tại

Các API dưới đây vẫn đang nằm trong inventory nghiệp vụ, nhưng **chưa thấy implement trong router hiện tại**:

- summary client riêng: `GET /clients/{id}/summary`
- notes CRUD riêng: `GET /clients/{id}/notes`, `POST /clients/{id}/notes`, `PATCH /clients/{id}/notes/{noteId}`, `DELETE /clients/{id}/notes/{noteId}`
- activities feed riêng: `GET /clients/{id}/activities`
- preference CRUD riêng: `GET /clients/{id}/preferences`, `PATCH /clients/{id}/preferences`, `POST /clients/{id}/preferences/tags`, `DELETE /clients/{id}/preferences/tags/{tag}`
- status riêng: `PATCH /clients/{id}/status`
- thao tác gửi listing theo CRUD đầy đủ: `PATCH /clients/{id}/listings/{clientListingId}`

> FE chỉ nên tích hợp các route đã có bên trên. Các route chưa implement nên xem như backlog hoặc cần xác nhận lại với backend.

---

## 8. Search / AI Search

> Router hiện tại trong `app/api/routers/search.py` đã có endpoint search listings thật cho MVP.
>
> FE nên coi `POST /search` là API chính để tìm listings theo query/filter chuẩn hóa.

### 8.1 Endpoint hiện có trong router

#### API đã có

- `POST /search`
- `POST /search/feedback`

#### Chức năng thực tế hiện tại

- `POST /search` nhận `SearchRequest` gồm `query_text` + filter và trả về danh sách listing đã phân trang
- `POST /search/feedback` ghi nhận feedback cơ bản cho một search query

#### Ghi chú cho FE

- `POST /search` là endpoint search listing thật trong MVP
- Response đã có `items`, `total`, `limit`, `offset`, `query_text`, `applied_filters`
- `POST /search/feedback` hiện là phần phụ trợ, có thể dùng sau khi có search query id
- Chưa có `GET /search` như endpoint chính; không nên phụ thuộc vào route này cho UI search thật

### 8.2 Các endpoint search trong inventory cũ

Các route dưới đây đang được liệt kê theo nghiệp vụ tương lai, nhưng **không thấy trong router hiện tại**:

- `GET /search/listings`
- `POST /search/ai`
- `GET /search/history`
- `GET /search/history/{id}`
- `POST /search/history/{id}/feedback`
- `GET /search/history/{id}/feedback`
- `GET /search/suggestions`
- `GET /search/autocomplete`

> Nếu FE cần search thật, cần xác nhận lại với backend trước khi integrate.

---

## 9. Chat / Conversation / Memory

> Router hiện tại trong `app/api/routers/chat.py` đã được tích hợp đầy đủ tính năng AI Orchestrator (LangGraph + Gemini), quản lý bộ nhớ ngắn hạn (summary) và bộ nhớ dài hạn (Mem0/Qdrant).

### 9.1 Endpoint hiện có trong router

#### API đã có

- `GET /chat/sessions` — Lấy danh sách session của broker hiện tại.
- `POST /chat/sessions` — Tạo session mới.
- `GET /chat/sessions/{session_id}` — Lấy chi tiết session.
- `PATCH /chat/sessions/{session_id}` — Cập nhật thông tin session (title, client_id).
- `DELETE /chat/sessions/{session_id}` — Xóa mềm session và toàn bộ tin nhắn liên quan.
- `GET /chat/sessions/{session_id}/messages` — Lấy lịch sử tin nhắn của session.
- `POST /chat/messages/ai` — Gửi tin nhắn chạy AI Orchestrator để nhận phản hồi từ AI Assistant.
- `GET /chat/sessions/{session_id}/memories` — Lấy toàn bộ bộ nhớ dài hạn (facts) của session.
- `DELETE /chat/memories/{memory_id}` — Xóa một memory fact cụ thể theo ID.
- `POST /chat/sessions/{session_id}/reset-memory` — Reset short-term summary và checkpoint đếm lượt chat.

#### Chức năng thực tế hiện tại

- **AI Orchestration**: Luồng `POST /chat/messages/ai` là cổng giao tiếp chính với AI. Nó chạy qua graph LangGraph để thu thập ngữ cảnh (Client Profile, Search queries/listings), đối chiếu long-term memory từ Qdrant, sau đó gọi Gemini sinh câu trả lời. Phản hồi trả về kèm telemetry metadata của request (`latency_ms`, `prompt_key`, `prompt_version`, `model_name`, `search_query_id` nếu có).
- **Background Memory Extraction**: Sau mỗi tin nhắn assistant được lưu, một background thread được khởi chạy tự động trích xuất các facts từ cuộc hội thoại và đẩy vào Mem0/Qdrant thông qua `infer=True`, đồng thời cập nhật summary ngắn hạn nếu đủ 5 lượt chat (turns).
- **Memory CRUD**: Hỗ trợ xem các memories của session (`GET /sessions/{session_id}/memories`) và xóa bỏ các memory bị sai (`DELETE /memories/{memory_id}`).

#### Ghi chú cho FE

- FE sử dụng `POST /chat/messages/ai` làm endpoint chat chính để chat với AI.
- Sử dụng `GET /chat/sessions/{session_id}/memories` để hiển thị các facts mà AI đã nhớ về khách hàng này, và cung cấp nút xóa gọi tới `DELETE /chat/memories/{memory_id}` nếu broker muốn dọn dẹp các facts không chuẩn xác.

---

## 10. Dashboard / Stats / Activity

> Chưa thấy các router này trong code hiện tại. Giữ lại ở đây như backlog để team cập nhật sau.

### 10.1 Dashboard tổng quan

#### Chức năng

- Số search, số listing active, số client
- Hoạt động gần đây

#### API backlog

- `GET /dashboard`
- `GET /dashboard/summary`
- `GET /dashboard/activity`

---

### 10.2 Báo cáo theo ngày

#### Chức năng

- Lấy thống kê theo ngày
- Theo metric key

#### API backlog

- `GET /stats/daily`
- `GET /stats/daily/{date}`
- `GET /stats/metrics`

#### Schema liên quan

- `daily_stats`

---

### 10.3 Activity log chung

#### Chức năng

- Ghi lại thao tác quan trọng
- Xem lịch sử theo user/resource

#### API backlog

- `GET /activity-logs`
- `GET /activity-logs/{id}`
- `POST /activity-logs`

---

### 10.4 Tracking sự kiện nghiệp vụ

#### Chức năng

- Log khi search, gửi listing, tạo client

#### API backlog

- `POST /events`
- `POST /events/batch`

#### Ghi chú

- Có thể map sang `activity_logs` hoặc `daily_stats` tùy loại event

---

## 11. Sync / Index Job

> Chưa thấy các router/job APIs này trong code hiện tại. Giữ như backlog.

### 11.1 Sync listing sang search index

#### Chức năng

- Đồng bộ listing sang search index
- Reindex theo lịch hoặc theo yêu cầu

#### API backlog

- `POST /sync/listings`
- `POST /sync/listings/{id}`
- `POST /sync/reindex`
- `GET /sync/jobs`
- `GET /sync/jobs/{id}`

#### Schema liên quan

- `sync_jobs`

---

### 11.2 Job monitoring

#### Chức năng

- Xem tiến trình job
- Xem lỗi job

#### API backlog

- `GET /jobs`
- `GET /jobs/{id}`
- `PATCH /jobs/{id}/retry`
- `PATCH /jobs/{id}/cancel`

---

## 12. Upload / File / Media

> Chưa thấy router file/media trong code hiện tại. Giữ như backlog.

### 12.1 Upload file chung

#### Chức năng

- Upload ảnh, excel, tài liệu
- Trả về URL file

#### API backlog

- `POST /files/upload`
- `POST /files/batch-upload`
- `GET /files/{id}`
- `DELETE /files/{id}`

---

### 12.2 Media gallery

#### Chức năng

- Danh sách file theo listing / client / chat

#### API backlog

- `GET /media`
- `GET /media/{id}`

---

## 13. Health / System

> Router health hiện có trong `app/api/routers/health.py`.
>
> Đây là endpoint nhỏ nhưng FE / devops đều có thể dùng để kiểm tra app còn sống hay không.

### 13.1 Healthcheck

#### API đã có

- `GET /health`

#### Response

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": {
    "status": "ok"
  }
}
```

#### Ghi chú cho FE

- Đây là endpoint đơn giản nhất để check backend up
- Chưa thấy các route `/health/live` hay `/health/ready` trong router hiện tại

### 13.2 Metadata hệ thống

#### API hiện chưa thấy

- `GET /meta`
- `GET /version`

> Nếu team cần version/build info cho FE, cần bổ sung router riêng sau.

---

## 14. Checklist ưu tiên coding MVP

### Bắt buộc trước

- [x] Auth / session / password reset (DONE)
- [x] User / profile (DONE)
- [x] Listing CRUD (DONE)
- [x] Client CRUD (DONE)
- [x] Search filter / AI search (DONE - `POST /search` is live)
- [x] Chat session / message / summary (DONE - Epic 6 LangGraph orchestrator, memory & prompt registry live)
- [x] Healthcheck (DONE)

### Nên làm ngay sau đó

- [x] Role / permission / RBAC guard (PARTIAL - core guard exists, CRUD permission APIs still pending)
- [ ] Import listing
- [ ] Dashboard summary
- [ ] Search history / feedback
- [ ] Sync listing sang index

### Có thể để cuối MVP

- [x] Memory layer đầy đủ (DONE - Mem0 Service + Qdrant integrated)
- File gallery nâng cao
- Job retry/cancel mở rộng

---

## 15. Ghi chú khi code

- Endpoint nào có ảnh hưởng dữ liệu thì nên có service riêng để dễ test
- Giữ API ngắn gọn và nhất quán
- Nếu một chức năng chưa phục vụ trực tiếp MVP thì không đưa vào file này
- Khi scope đổi, cập nhật lại inventory trước rồi mới code
