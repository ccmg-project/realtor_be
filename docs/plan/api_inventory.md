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

### 5.1 Quản lý role

#### Chức năng

- Xem danh sách role
- Xem chi tiết role
- Xem role của một user cụ thể
- Xem role của user đang đăng nhập
- Tạo role
- Sửa role
- Xoá role
- Gán role cho user

#### API

- `GET /roles`
- `GET /roles/{id}`
- `GET /roles/users/{userId}`
- `GET /roles/me`
- `POST /roles`
- `PATCH /roles/{id}`
- `DELETE /roles/{id}`
- `GET /roles/{id}/users`
- `POST /roles/{id}/users`
- `DELETE /roles/{id}/users/{userId}`

#### Role sử dụng

- `super_admin`: quản lý role toàn hệ thống
- `tenant_admin`: quản lý role trong tenant nếu product cho phép

---

### 5.2 Quản lý permission

#### Chức năng

- Xem permission
- Tạo / sửa / xoá permission
- Gán permission cho role

#### API

- `GET /permissions`
- `POST /permissions`
- `GET /permissions/{id}`
- `PATCH /permissions/{id}`
- `DELETE /permissions/{id}`
- `GET /roles/{id}/permissions`
- `POST /roles/{id}/permissions`
- `DELETE /roles/{id}/permissions/{permissionId}`

#### Role sử dụng

- `super_admin`: tạo và gán permission
- `tenant_admin`: chỉ dùng nếu product cho phép cấu hình quyền trong tenant

---

### 5.3 Tenant isolation và RBAC guard

#### Chức năng

- Chặn user truy cập dữ liệu ngoài tenant
- Chặn user truy cập tài nguyên ngoài scope role/permission
- Kiểm tra ownership khi làm việc với resource cá nhân
- Dùng chung cho listing, client, chat, search, dashboard

#### API / dependency gợi ý

- Không cần endpoint riêng cho guard
- Dùng dependency như `get_current_user`, `require_roles`, `require_permissions`, `require_tenant_access`, `require_ownership`
- Các endpoint nghiệp vụ sẽ gắn guard theo ngữ cảnh riêng

#### Role sử dụng

- `super_admin`: truy cập toàn hệ thống
- `tenant_admin`: truy cập toàn bộ dữ liệu trong tenant của mình
- `broker`: chỉ truy cập dữ liệu được gán hoặc do mình tạo

---

### 5.4 Audit log tối thiểu

#### Chức năng

- Xem log thay đổi hệ thống
- Lọc theo user, resource, thời gian

#### API

- `GET /audit-logs`
- `GET /audit-logs/{id}`

---

## 6. Listing

### 6.1 CRUD listing

#### Chức năng

- Tạo listing
- Xem danh sách listing
- Xem chi tiết listing
- Cập nhật listing
- Xoá listing
- Đổi trạng thái listing

#### API

- `GET /listings` (hỗ trợ query params: `q`, `status`, `min_price`, `max_price`, `min_area`, `max_area`, `property_type`, `listing_type`, `limit`, `offset`)
- `POST /listings`
- `GET /listings/{id}`
- `PATCH /listings/{id}`
- `DELETE /listings/{id}`
- `PATCH /listings/{id}/status`

#### Ví dụ Response GET /listings:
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
        "price": 6850000000,
        ...
      }
    ],
    "total": 100,
    "limit": 10,
    "offset": 0
  }
}
```

#### Role sử dụng

- `super_admin`: toàn quyền nếu scope toàn hệ thống
- `tenant_admin`: quản lý listing trong tenant (bỏ qua check ownership)
- `broker`: chỉ CRUD trên listing do mình tạo (hệ thống sẽ check `owner_user_id`)

#### Schema liên quan

- `listings`
- `activity_logs`
- `daily_stats`

---

### 6.2 Media / ảnh / tài liệu listing

#### Chức năng

- Upload ảnh
- Xoá ảnh
- Sắp xếp media

#### API

- `POST /listings/{id}/media`
- `GET /listings/{id}/media`
- `DELETE /listings/{id}/media/{mediaId}`
- `PATCH /listings/{id}/media/reorder`

---

### 6.3 Tag / attribute / metadata listing

#### Chức năng

- Quản lý tag, thuộc tính, tiện ích, đặc tính
- Lưu metadata cấu trúc cho search và AI

#### API

- `PATCH /listings/{id}/tags`
- `PATCH /listings/{id}/attributes`
- `PATCH /listings/{id}/geo`
- `PATCH /listings/{id}/source`

---

### 6.4 Import listing

#### Chức năng

- Import listing từ file
- Theo dõi job import

#### API

- `POST /listings/import`
- `GET /listings/import-jobs`
- `GET /listings/import-jobs/{jobId}`

#### Schema liên quan

- `import_jobs`

---

### 6.5 Listing analytics tối thiểu

#### Chức năng

- Theo dõi listing được xem nhiều
- Theo dõi listing nổi bật

#### API

- `GET /listings/{id}/stats`
- `GET /listings/popular`
- `GET /listings/trending`

---

## 7. CRM / Client

### 7.1 CRUD client

#### Chức năng

- Tạo client
- Xem danh sách client
- Xem chi tiết client
- Cập nhật client
- Xoá client
- Lọc theo trạng thái, nhu cầu, ngân sách

#### API

- `GET /clients`
- `POST /clients`
- `GET /clients/{id}`
- `PATCH /clients/{id}`
- `DELETE /clients/{id}`
- `GET /clients/{id}/summary`

#### Role sử dụng

- `super_admin`: toàn quyền nếu cần
- `tenant_admin`: xem/quản lý client trong tenant
- `broker`: quản lý client của chính mình

#### Schema liên quan

- `clients`
- `activity_logs`

---

### 7.2 Ghi chú khách hàng / lịch sử tư vấn

#### Chức năng

- Thêm note cho client
- Xem timeline tương tác
- Cập nhật summary tư vấn

#### API

- `GET /clients/{id}/notes`
- `POST /clients/{id}/notes`
- `PATCH /clients/{id}/notes/{noteId}`
- `DELETE /clients/{id}/notes/{noteId}`
- `GET /clients/{id}/activities`

---

### 7.3 Preference / nhu cầu khách hàng

#### Chức năng

- Cập nhật ngân sách, khu vực quan tâm, loại BĐS, mục tiêu mua/thuê
- Lưu preference cho AI dùng làm context

#### API

- `GET /clients/{id}/preferences`
- `PATCH /clients/{id}/preferences`
- `POST /clients/{id}/preferences/tags`
- `DELETE /clients/{id}/preferences/tags/{tag}`

---

### 7.4 Gán listing cho client

#### Chức năng

- Gửi listing cho khách
- Xem listing đã gửi
- Thu hồi / đổi trạng thái send

#### API

- `GET /clients/{id}/listings`
- `POST /clients/{id}/listings`
- `PATCH /clients/{id}/listings/{clientListingId}`
- `DELETE /clients/{id}/listings/{clientListingId}`

#### Schema liên quan

- `client_listings`

---

### 7.5 Trạng thái khách hàng

#### Chức năng

- Chuyển trạng thái khách: new / care / viewing / closed / canceled

#### API

- `PATCH /clients/{id}/status`

---

## 8. Search / AI Search

### 8.1 Tìm kiếm listing bằng filter

#### Chức năng

- Tìm theo giá, diện tích, loại BĐS, khu vực, trạng thái, tag
- Sort, paginate, filter nâng cao

#### API

- `GET /search/listings`

#### Role sử dụng

- `super_admin`: xem tất cả nếu có scope toàn hệ thống
- `tenant_admin`: xem toàn bộ listing tenant
- `broker`: xem listing được chia sẻ hoặc do mình tạo

---

### 8.2 Tìm kiếm bằng ngôn ngữ tự nhiên

#### Chức năng

- Parse câu hỏi tự nhiên thành filter
- Trả kết quả cùng intent

#### API

- `POST /search/ai`

---

### 8.3 Lưu lịch sử search

#### Chức năng

- Ghi log query
- Liên kết query với client / chat session
- Lưu feedback của broker

#### API

- `GET /search/history`
- `GET /search/history/{id}`
- `POST /search/history/{id}/feedback`
- `GET /search/history/{id}/feedback`

#### Schema liên quan

- `search_queries`
- `search_feedback`

---

### 8.4 Search suggestions / autocomplete

#### Chức năng

- Gợi ý từ khóa, khu vực, loại BĐS

#### API

- `GET /search/suggestions`
- `GET /search/autocomplete`

---

## 9. Chat / Conversation / Memory

### 9.1 Chat session

#### Chức năng

- Tạo session chat mới
- Xem danh sách session theo broker/client
- Xem chi tiết session
- Đóng session

#### API

- `GET /chat/sessions`
- `POST /chat/sessions`
- `GET /chat/sessions/{sessionId}`
- `PATCH /chat/sessions/{sessionId}`
- `DELETE /chat/sessions/{sessionId}`

#### Schema liên quan

- `chat_sessions`

---

### 9.2 Chat message

#### Chức năng

- Gửi tin nhắn
- Nhận phản hồi AI
- Xem lịch sử message

#### API

- `GET /chat/sessions/{sessionId}/messages`
- `POST /chat/sessions/{sessionId}/messages`
- `POST /chat/sessions/{sessionId}/messages/ai`

#### Role sử dụng

- `super_admin`: dùng cho giám sát hoặc test nếu product cho phép
- `tenant_admin`: xem và can thiệp hội thoại trong tenant
- `broker`: chỉ xem hội thoại của chính mình hoặc client mình phụ trách

---

### 9.3 Summary hội thoại

#### Chức năng

- Tạo summary theo cụm hội thoại
- Reset bộ đếm sau khi tóm tắt
- Dùng summary làm context ngắn hạn

#### API

- `POST /chat/sessions/{sessionId}/summarize`
- `GET /chat/sessions/{sessionId}/summary`
- `PATCH /chat/sessions/{sessionId}/summary`

---

### 9.4 Memory dài hạn

#### Chức năng

- Lưu fact quan trọng: sở thích, khu vực, ngân sách, loại BĐS
- Truy xuất memory liên quan khi chat
- Đồng bộ với AI memory layer

#### API

- `GET /memories`
- `GET /memories/{id}`
- `POST /memories`
- `PATCH /memories/{id}`
- `DELETE /memories/{id}`
- `POST /memories/search`
- `POST /memories/sync`

#### Schema liên quan

- `chat_sessions.context_json`
- `chat_sessions.summary_text`

> Nếu sau này có bảng memory riêng thì tài liệu sẽ bổ sung lại.

---

### 9.5 Gắn chat với client / search

#### Chức năng

- Link session với client
- Link session với search query

#### API

- `PATCH /chat/sessions/{sessionId}/client`
- `PATCH /chat/sessions/{sessionId}/context`

---

## 10. Dashboard / Stats / Activity

### 10.1 Dashboard tổng quan

#### Chức năng

- Số search, số listing active, số client
- Hoạt động gần đây

#### API

- `GET /dashboard`
- `GET /dashboard/summary`
- `GET /dashboard/activity`

---

### 10.2 Báo cáo theo ngày

#### Chức năng

- Lấy thống kê theo ngày
- Theo metric key

#### API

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

#### API

- `GET /activity-logs`
- `GET /activity-logs/{id}`
- `POST /activity-logs`

---

### 10.4 Tracking sự kiện nghiệp vụ

#### Chức năng

- Log khi search, gửi listing, tạo client

#### API

- `POST /events`
- `POST /events/batch`

#### Ghi chú

- Có thể map sang `activity_logs` hoặc `daily_stats` tùy loại event

---

## 11. Sync / Index Job

### 11.1 Sync listing sang search index

#### Chức năng

- Đồng bộ listing sang search index
- Reindex theo lịch hoặc theo yêu cầu

#### API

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

#### API

- `GET /jobs`
- `GET /jobs/{id}`
- `PATCH /jobs/{id}/retry`
- `PATCH /jobs/{id}/cancel`

---

## 12. Upload / File / Media

### 12.1 Upload file chung

#### Chức năng

- Upload ảnh, excel, tài liệu
- Trả về URL file

#### API

- `POST /files/upload`
- `POST /files/batch-upload`
- `GET /files/{id}`
- `DELETE /files/{id}`

---

### 12.2 Media gallery

#### Chức năng

- Danh sách file theo listing / client / chat

#### API

- `GET /media`
- `GET /media/{id}`

---

## 13. Health / System

### 13.1 Healthcheck

#### Chức năng

- Kiểm tra backend còn sống hay không

#### API

- `GET /health`
- `GET /health/live`
- `GET /health/ready`

---

### 13.2 Metadata hệ thống

#### Chức năng

- Lấy version, environment, build info

#### API

- `GET /meta`
- `GET /version`

---

## 14. Checklist ưu tiên coding MVP

### Bắt buộc trước
- [x] Auth / session / password reset (DONE)
- [x] User / profile (DONE)
- [x] Listing CRUD (DONE)
- [x] Client CRUD (PLACEHOLDER - RBAC READY)
- [x] Search filter / AI search (PLACEHOLDER - RBAC READY)
- [x] Chat session / message / summary (PLACEHOLDER - RBAC READY)
- [x] Healthcheck (DONE)

### Nên làm ngay sau đó
- [x] Role / permission / RBAC guard (DONE)
- [ ] Import listing
- [ ] Dashboard summary
- [ ] Search history / feedback
- [ ] Sync listing sang index

### Có thể để cuối MVP

- Memory layer đầy đủ
- File gallery nâng cao
- Job retry/cancel mở rộng

---

## 15. Ghi chú khi code

- Endpoint nào có ảnh hưởng dữ liệu thì nên có service riêng để dễ test
- Giữ API ngắn gọn và nhất quán
- Nếu một chức năng chưa phục vụ trực tiếp MVP thì không đưa vào file này
- Khi scope đổi, cập nhật lại inventory trước rồi mới code
