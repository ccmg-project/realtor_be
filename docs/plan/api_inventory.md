# API & Function Inventory - Realtor AI Copilot MVP

Tài liệu này chỉ giữ đúng phạm vi MVP hiện tại để dùng trực tiếp khi code.

### Bao gồm

- Auth / session / password reset
- User / profile / broker settings
- Role / permission cho quản trị quyền cơ bản
- Tenant guard để chặn truy cập dữ liệu ngoài phạm vi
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

## 1. Nguyên tắc đặt API

- Auth dùng prefix `/auth`
- Resource chính dùng plural noun: `/users`, `/listings`, `/clients`
- API cho dashboard / thống kê dùng `/dashboard` hoặc `/stats`
- API cho chat / AI search tách riêng để dễ mở rộng
- Mỗi chức năng chỉ giữ endpoint cần thiết nhất để code MVP

---

## 2. Auth / Session / Password

### 2.1 Đăng nhập / đăng xuất / refresh token

**Chức năng**

- Đăng nhập bằng email + mật khẩu
- Lưu session đăng nhập
- Làm mới access token
- Đăng xuất 1 phiên đăng nhập
- Lấy thông tin user hiện tại để FE hydrate state

**API đã làm**

- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`

**Request/response thực tế**

- `POST /auth/login`
  - body
    - `email`
    - `password`
  - response
    - `user`
    - `tokens.access_token`
    - `tokens.refresh_token`
    - `tokens.token_type`
    - `tokens.expires_in`
- `POST /auth/refresh`
  - header
    - `X-Refresh-Token: <refresh_token>`
  - response giống `login`
- `POST /auth/logout`
  - header
    - `X-Refresh-Token: <refresh_token>`
  - response
    - `{ "message": "logged out" }`
- `GET /auth/me`
  - header
    - `Authorization: Bearer <access_token>`
  - response
    - `UserPublic`

**Liên quan schema**

- `users`
- `user_sessions`

**Role sử dụng**

- `admin` / `super_admin`: đăng nhập bình thường, có thể vào toàn bộ màn hình quản trị
- `broker` / `agent`: đăng nhập bình thường, chỉ thấy dữ liệu nghiệp vụ của mình / tenant mình
- `tenant_admin`: đăng nhập bình thường, dùng để quản trị user/role trong tenant
- `super_admin`: quản trị toàn hệ thống, có thể cấu hình role và permission hệ thống

**Gợi ý cho FE**

- Sau `login`, FE lưu `access_token` và `refresh_token` ở nơi an toàn theo chiến lược của dự án.
- FE set `Authorization: Bearer <access_token>` cho các API cần auth.
- Khi access token hết hạn, FE gọi `POST /auth/refresh` với `X-Refresh-Token` để lấy token mới.
- Khi logout, FE gọi `POST /auth/logout` rồi xoá token local.
- `GET /auth/me` nên gọi lúc app khởi động để hydrate user state.

### 2.2 Quên mật khẩu / đặt lại mật khẩu

**Chức năng**

- User nhập email để nhận link reset password
- Hệ thống gửi email chứa token reset 1 lần, có thời hạn
- User dùng token để đặt mật khẩu mới

**API đã làm**

- `POST /auth/forgot-password`
- `POST /auth/reset-password`

**Request/response thực tế**

- `POST /auth/forgot-password`
  - body
    - `email`
  - response
    - `{"message": "If the email exists, a reset link has been sent"}` hoặc schema tương đương an toàn
  - FE không cần hiển thị khác nhau giữa email có tồn tại hay không
- `POST /auth/reset-password`
  - body
    - `token`
    - `new_password`
  - response
    - `{"message": "password reset successfully"}` hoặc schema tương đương

**Liên quan schema**

- `password_reset_tokens` (model/repository hiện đã có trong code)
- `users`
- `user_sessions` (revoke session cũ khi reset)

**Role sử dụng**

- Không cần role đặc biệt. Endpoint này là public, không cần auth.

**Gợi ý cho FE**

- Màn hình “Quên mật khẩu” chỉ cần 1 input email.
- Khi submit, FE gọi `POST /auth/forgot-password`.
- FE luôn hiển thị message trung tính kiểu “Nếu email hợp lệ, chúng tôi đã gửi link đặt lại mật khẩu”.
- Link trong email trỏ về FE route dạng `/reset-password?token=...`.
- Màn hình reset password đọc `token` từ query string và gửi cùng `new_password` lên API.
- Sau khi reset thành công, FE redirect user về login.

### 2.3 Đổi mật khẩu

**Chức năng**

- User đang đăng nhập đổi mật khẩu

**API**

- `POST /auth/change-password`

### 2.4 Session management

**Chức năng**

- Xem session đang hoạt động
- Revoke session

**API**

- `GET /users/me/sessions`
- `DELETE /users/me/sessions/{sessionId}`
- `DELETE /users/me/sessions`

---

## 3. User / Broker / Profile

### 3.1 Hồ sơ cá nhân

**Chức năng**

- Xem profile của chính mình
- Cập nhật tên, số điện thoại, avatar, broker settings

**API**

- `GET /users/me`
- `PATCH /users/me`
- `PATCH /users/me/broker-settings`

**Liên quan schema**

- `users.broker_settings`

### 3.2 Quản lý user trong tenant

**Chức năng**

- Admin xem danh sách user
- Tạo user mới
- Cập nhật user
- Kích hoạt / vô hiệu hóa / khóa tài khoản
- Phân role cho user

**API**

- `GET /users`
- `POST /users`
- `GET /users/{id}`
- `PATCH /users/{id}`
- `PATCH /users/{id}/status`
- `PATCH /users/{id}/role`
- `DELETE /users/{id}`

**Role sử dụng**

- `super_admin`: xem/quản trị toàn hệ thống nếu product cho phép
- `tenant_admin`: quản lý user trong tenant của mình
- `admin`: quản lý user nghiệp vụ theo phạm vi được cấp
- `broker` / `agent`: thường chỉ xem/sửa chính hồ sơ của mình, không quản trị user khác

**Ghi chú**

- `DELETE` có thể là soft delete theo `deleted_at`

---

## 4. Role / Permission / Policy

### 4.1 Quản lý role

**Chức năng**

- Xem danh sách role
- Tạo role
- Sửa role
- Xoá role
- Gán role cho user

**Role sử dụng**

- `super_admin`: quản lý role toàn hệ thống
- `tenant_admin`: có thể được phép quản lý role trong tenant nếu product muốn mở
- `admin`: thường chỉ xem role hoặc gán user theo quyền được cấp

**API**

- `GET /roles`
- `POST /roles`
- `GET /roles/{id}`
- `PATCH /roles/{id}`
- `DELETE /roles/{id}`
- `GET /roles/{id}/users`
- `POST /roles/{id}/users`
- `DELETE /roles/{id}/users/{userId}`

### 4.2 Quản lý permission

**Chức năng**

- Xem permission
- Tạo / sửa / xoá permission
- Gán permission cho role

**Role sử dụng**

- `super_admin`: tạo và gán permission
- `tenant_admin`: chỉ dùng nếu product cho phép cấu hình quyền trong tenant
- `admin`: thường chỉ xem, không sửa permission hệ thống

**API**

- `GET /permissions`
- `POST /permissions`
- `GET /permissions/{id}`
- `PATCH /permissions/{id}`
- `DELETE /permissions/{id}`
- `GET /roles/{id}/permissions`
- `POST /roles/{id}/permissions`
- `DELETE /roles/{id}/permissions/{permissionId}`

### 4.3 Tenant isolation và RBAC guard

**Chức năng**

- Chặn user truy cập dữ liệu ngoài tenant
- Chặn user truy cập tài nguyên ngoài scope role/permission
- Kiểm tra ownership khi thao tác resource cá nhân
- Định nghĩa guard dùng chung cho listing, client, chat, search, dashboard

**Role sử dụng**

- `super_admin`: truy cập toàn hệ thống
- `tenant_admin`: truy cập toàn bộ dữ liệu trong tenant của mình
- `broker`: chỉ truy cập dữ liệu nghiệp vụ được gán hoặc do mình tạo

**API / dependency gợi ý**

- Không cần endpoint riêng cho guard
- Dùng dependency kiểu `get_current_user`, `require_roles`, `require_permissions`, `require_tenant_access`, `require_ownership`
- Các endpoint nghiệp vụ như `GET /listings`, `POST /clients`, `GET /chat/sessions` sẽ áp guard theo ngữ cảnh

### 4.4 Audit log tối thiểu

**Chức năng**

- Xem log thay đổi hệ thống
- Lọc theo user, resource, thời gian

**API**

- `GET /audit-logs`
- `GET /audit-logs/{id}`

---

## 5. Listing

### 5.1 CRUD listing

**Chức năng**

- Tạo listing
- Xem danh sách listing
- Xem chi tiết listing
- Cập nhật listing
- Xoá listing
- Đổi trạng thái listing

**Role sử dụng**

- `super_admin`: toàn quyền nếu có scope toàn hệ thống
- `tenant_admin`: quản lý listing trong tenant
- `broker`: chỉ CRUD trên listing do mình tạo hoặc được phân quyền
- `admin`: tạo/sửa/xoá listing trong phạm vi được cấp
- `broker` / `agent`: tạo và quản lý listing của chính mình nếu business cho phép

**API**

- `GET /listings`
- `POST /listings`
- `GET /listings/{id}`
- `PATCH /listings/{id}`
- `DELETE /listings/{id}`
- `PATCH /listings/{id}/status`

**Liên quan schema**

- `listings`
- `activity_logs`
- `daily_stats`

### 5.2 Media / ảnh / tài liệu listing

**Chức năng**

- Upload ảnh
- Xoá ảnh
- Sắp xếp media

**API**

- `POST /listings/{id}/media`
- `GET /listings/{id}/media`
- `DELETE /listings/{id}/media/{mediaId}`
- `PATCH /listings/{id}/media/reorder`

### 5.3 Tag / attribute / metadata listing

**Chức năng**

- Quản lý tag, thuộc tính, tiện ích, đặc tính
- Lưu metadata cấu trúc cho search và AI

**API**

- `PATCH /listings/{id}/tags`
- `PATCH /listings/{id}/attributes`
- `PATCH /listings/{id}/geo`
- `PATCH /listings/{id}/source`

### 5.4 Import listing

**Chức năng**

- Import listing từ file
- Theo dõi job import

**API**

- `POST /listings/import`
- `GET /listings/import-jobs`
- `GET /listings/import-jobs/{jobId}`

**Liên quan schema**

- `import_jobs`

### 5.5 Listing analytics tối thiểu

**Chức năng**

- Theo dõi listing được xem nhiều
- Theo dõi listing nổi bật

**API**

- `GET /listings/{id}/stats`
- `GET /listings/popular`
- `GET /listings/trending`

---

## 6. CRM / Client

### 6.1 CRUD client

**Chức năng**

- Tạo client
- Xem danh sách client
- Xem chi tiết client
- Cập nhật client
- Xoá client
- Lọc theo trạng thái, nhu cầu, ngân sách

**Role sử dụng**

- `super_admin`: toàn quyền nếu cần
- `tenant_admin`: xem/quản lý client trong tenant
- `broker`: quản lý client của chính mình
- `admin`: quản lý khách hàng theo phạm vi được cấp
- `broker` / `agent`: CRUD client của chính mình

**API**

- `GET /clients`
- `POST /clients`
- `GET /clients/{id}`
- `PATCH /clients/{id}`
- `DELETE /clients/{id}`
- `GET /clients/{id}/summary`

**Liên quan schema**

- `clients`
- `activity_logs`

### 6.2 Ghi chú khách hàng / lịch sử tư vấn

**Chức năng**

- Thêm note cho client
- Xem timeline tương tác
- Cập nhật summary tư vấn

**API**

- `GET /clients/{id}/notes`
- `POST /clients/{id}/notes`
- `PATCH /clients/{id}/notes/{noteId}`
- `DELETE /clients/{id}/notes/{noteId}`
- `GET /clients/{id}/activities`

### 6.3 Preference / nhu cầu khách hàng

**Chức năng**

- Cập nhật ngân sách, khu vực quan tâm, loại BĐS, mục tiêu mua/thuê
- Lưu preference cho AI dùng làm context

**API**

- `GET /clients/{id}/preferences`
- `PATCH /clients/{id}/preferences`
- `POST /clients/{id}/preferences/tags`
- `DELETE /clients/{id}/preferences/tags/{tag}`

### 6.4 Gán listing cho client

**Chức năng**

- Gửi listing cho khách
- Xem listing đã gửi
- Thu hồi / đổi trạng thái send

**API**

- `GET /clients/{id}/listings`
- `POST /clients/{id}/listings`
- `PATCH /clients/{id}/listings/{clientListingId}`
- `DELETE /clients/{id}/listings/{clientListingId}`

**Liên quan schema**

- `client_listings`

### 6.5 Trạng thái khách hàng

**Chức năng**

- Chuyển trạng thái khách: new / care / viewing / closed / canceled

**API**

- `PATCH /clients/{id}/status`

---

## 7. Search / AI Search

### 7.1 Tìm kiếm listing bằng filter

**Chức năng**

- Tìm theo giá, diện tích, loại BĐS, khu vực, trạng thái, tag
- Sort, paginate, filter nâng cao

**Role sử dụng**

- `super_admin`: xem tất cả nếu có scope toàn hệ thống
- `tenant_admin`: xem toàn bộ listing tenant
- `broker`: xem listing được chia sẻ hoặc do mình tạo
- `admin`: xem listing theo phạm vi được cấp
- `broker` / `agent`: xem listing phục vụ công việc của mình

**API**

- `GET /search/listings`

### 7.2 Tìm kiếm bằng ngôn ngữ tự nhiên

**Chức năng**

- Parse câu hỏi tự nhiên thành filter
- Trả kết quả cùng intent

**API**

- `POST /search/ai`

### 7.3 Lưu lịch sử search

**Chức năng**

- Ghi log query
- Liên kết query với client / chat session
- Lưu feedback của broker

**API**

- `GET /search/history`
- `GET /search/history/{id}`
- `POST /search/history/{id}/feedback`
- `GET /search/history/{id}/feedback`

**Liên quan schema**

- `search_queries`
- `search_feedback`

### 7.4 Search suggestions / autocomplete

**Chức năng**

- Gợi ý từ khóa, khu vực, loại BĐS

**API**

- `GET /search/suggestions`
- `GET /search/autocomplete`

---

## 8. Chat / Conversation / Memory

### 8.1 Chat session

**Chức năng**

- Tạo session chat mới
- Danh sách session theo broker/client
- Xem chi tiết session
- Đóng session

**API**

- `GET /chat/sessions`
- `POST /chat/sessions`
- `GET /chat/sessions/{sessionId}`
- `PATCH /chat/sessions/{sessionId}`
- `DELETE /chat/sessions/{sessionId}`

**Liên quan schema**

- `chat_sessions`

### 8.2 Chat message

**Chức năng**

- Gửi tin nhắn
- Nhận phản hồi AI
- Lấy lịch sử message

**Role sử dụng**

- `super_admin`: dùng cho giám sát hoặc test nếu product cho phép
- `tenant_admin`: xem và can thiệp hội thoại trong tenant
- `broker`: chỉ xem hội thoại của chính mình hoặc client mình phụ trách
- `admin`: sử dụng chat AI trong nghiệp vụ hằng ngày
- `broker` / `agent`: role chính của chat/search trong MVP

**API**

- `GET /chat/sessions/{sessionId}/messages`
- `POST /chat/sessions/{sessionId}/messages`
- `POST /chat/sessions/{sessionId}/messages/ai`

### 8.3 Summary hội thoại

**Chức năng**

- Tạo summary theo cụm hội thoại
- Reset bộ đếm sau khi tóm tắt
- Lấy summary làm context ngắn hạn

**API**

- `POST /chat/sessions/{sessionId}/summarize`
- `GET /chat/sessions/{sessionId}/summary`
- `PATCH /chat/sessions/{sessionId}/summary`

### 8.4 Memory dài hạn

**Chức năng**

- Lưu fact quan trọng: sở thích, khu vực, ngân sách, loại BĐS
- Truy xuất memory liên quan khi chat
- Đồng bộ với AI memory layer

**API**

- `GET /memories`
- `GET /memories/{id}`
- `POST /memories`
- `PATCH /memories/{id}`
- `DELETE /memories/{id}`
- `POST /memories/search`
- `POST /memories/sync`

**Liên quan schema**

- `agent_memories` nếu được dùng trong implementation tiếp theo
- `chat_sessions.context_json`
- `chat_sessions.summary_text`

### 8.5 Gắn chat với client / search

**Chức năng**

- Link session với client
- Link session với search query

**API**

- `PATCH /chat/sessions/{sessionId}/client`
- `PATCH /chat/sessions/{sessionId}/context`

---

## 9. Dashboard / Stats / Activity

### 9.1 Dashboard tổng quan

**Chức năng**

- Số search, số listing active, số client
- Hoạt động gần đây

**API**

- `GET /dashboard`
- `GET /dashboard/summary`
- `GET /dashboard/activity`

### 9.2 Báo cáo theo ngày

**Chức năng**

- Lấy thống kê theo ngày
- Theo metric key

**API**

- `GET /stats/daily`
- `GET /stats/daily/{date}`
- `GET /stats/metrics`

**Liên quan schema**

- `daily_stats`

### 9.3 Activity log chung

**Chức năng**

- Ghi lại thao tác quan trọng
- Xem lịch sử theo user/resource

**API**

- `GET /activity-logs`
- `GET /activity-logs/{id}`
- `POST /activity-logs`

### 9.4 Tracking sự kiện nghiệp vụ

**Chức năng**

- Log khi search, gửi listing, tạo client

**API**

- `POST /events`
- `POST /events/batch`

**Ghi chú**

- Có thể map sang `activity_logs` hoặc `daily_stats` tùy event type

---

## 10. Sync / Index Job

### 10.1 Sync listing sang search index

**Chức năng**

- Đồng bộ listing sang index
- Reindex theo lịch hoặc theo yêu cầu

**API**

- `POST /sync/listings`
- `POST /sync/listings/{id}`
- `POST /sync/reindex`
- `GET /sync/jobs`
- `GET /sync/jobs/{id}`

**Liên quan schema**

- `sync_jobs`

### 10.2 Job monitoring

**Chức năng**

- Xem tiến trình job
- Xem lỗi job

**API**

- `GET /jobs`
- `GET /jobs/{id}`
- `PATCH /jobs/{id}/retry`
- `PATCH /jobs/{id}/cancel`

---

## 11. Upload / File / Media

### 11.1 Upload file chung

**Chức năng**

- Upload ảnh, excel, tài liệu
- Trả về URL file

**API**

- `POST /files/upload`
- `POST /files/batch-upload`
- `GET /files/{id}`
- `DELETE /files/{id}`

### 11.2 Media gallery

**Chức năng**

- List file theo listing/client/chat

**API**

- `GET /media`
- `GET /media/{id}`

---

## 12. Health / System

### 12.1 Healthcheck

**Chức năng**

- Kiểm tra backend sống/chết

**API**

- `GET /health`
- `GET /health/live`
- `GET /health/ready`

### 12.2 Metadata hệ thống

**Chức năng**

- Lấy version, environment, build info

**API**

- `GET /meta`
- `GET /version`

---

## 13. Checklist ưu tiên coding MVP

### Bắt buộc trước

- Auth / session / password reset
- User / profile
- Listing CRUD
- Client CRUD
- Search filter / AI search
- Chat session / message / summary
- Activity log tối thiểu

### Nên làm ngay sau đó

- Role / permission / policy
- Import listing
- Dashboard summary
- Search history / feedback
- Sync listing sang index

### Có thể để cuối MVP

- Memory layer đầy đủ
- File gallery nâng cao
- Job retry/cancel mở rộng

---

## 14. Ghi chú implementation

- Endpoint nào có hậu quả dữ liệu thì nên có service riêng để test dễ hơn
- Giữ API ngắn, nhất quán, tránh thêm route không cần thiết
- Nếu một chức năng chưa phục vụ trực tiếp MVP thì không đưa vào file này
