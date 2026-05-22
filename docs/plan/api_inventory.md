# API & Function Inventory - Realtor AI Copilot (Thực Tế Dự Án)

Tài liệu này cung cấp danh sách đầy đủ, chính xác về các API hiện có trong dự án backend Realtor AI Copilot (`app/api/routers`). Được đồng bộ trực tiếp từ mã nguồn — mọi endpoint liệt kê ở đây đều có router thực tế trong codebase.

**Cập nhật lần cuối:** Đồng bộ từ `app/api/routers/*.py` (8 router files).

---

## 1. Cấu trúc Response chuẩn (API Wrapper)

Tất cả các API (ngoại trừ `/health` và các endpoint luồng đặc biệt) đều sử dụng cấu trúc phản hồi JSON nhất quán.

### 1.1 Phản hồi thành công (BaseResponse)

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": { ... }
}
```

### 1.2 Phản hồi lỗi

```json
{
  "success": false,
  "status_code": 400,
  "message": "Mô tả lỗi",
  "details": { ... }
}
```

---

## 2. Cơ chế Xác thực & Phân quyền

### 2.1 Bearer Token JWT
- Truyền Header `Authorization: Bearer <access_token>` với mọi request cần xác thực.
- Các endpoint refresh/logout đọc `refresh_token` từ **HTTP-Only Cookie**.

### 2.2 Tenant Isolation
- Các router Listing, Client, Search, Chat, User đều có `dependencies=[Depends(get_tenant_context)]`.
- Hệ thống tự động lấy `tenant_id` từ user đang đăng nhập để cô lập dữ liệu.

### 2.3 RBAC Guard + Ownership Check
- **RBAC Guard**: `permission_guard(resource, action)` — kiểm tra vai trò có quyền hạn tương ứng.
- **Ownership**: BROKER chỉ thao tác được tài nguyên do mình tạo (`broker_user_id` hoặc `owner_user_id`). TENANT_ADMIN và SUPER_ADMIN có quyền trên toàn tenant.

---

## 3. Danh sách API Thực Tế

### 3.1 Health Check (`/health`)

#### [GET] `/health`
- **Mô tả**: Kiểm tra trạng thái dịch vụ — PostgreSQL, Qdrant và các config bắt buộc.
- **Quyền truy cập**: **Public** (Không cần Token).
- **Response** (`HealthResponse` — không bọc BaseResponse):
  ```json
  {
    "status": "ok",
    "version": "0.1.0",
    "components": {
      "postgres": { "status": "ok", "latency_ms": 3.21, "detail": null },
      "qdrant": { "status": "ok", "latency_ms": 12.5, "detail": "2 collection(s)" },
      "config": { "status": "ok", "detail": null }
    }
  }
  ```
- **HTTP codes**: `200` khi ok/degraded, `503` khi có thành phần bắt buộc lỗi (`error`).

---

### 3.2 Xác thực & Tài khoản (`/auth`)

#### [POST] `/auth/register`
- **Mô tả**: Đăng ký tài khoản mới (chưa gắn tenant).
- **Quyền truy cập**: **Public**.
- **Request Body**:
  - `email` (EmailStr, Bắt buộc)
  - `password` (String, min 8 ký tự, Bắt buộc)
  - `full_name` (String, min 2 ký tự, Bắt buộc)
- **Response** (`BaseResponse[RegisterResponse]`):
  ```json
  {
    "success": true, "status_code": 200, "message": "Success",
    "data": {
      "user": { "id": 1, "tenant_id": null, "email": "...", "full_name": "...", "role_code": null, "status": "active", "permissions": [] },
      "message": "Account created successfully."
    }
  }
  ```

#### [POST] `/auth/login`
- **Mô tả**: Đăng nhập bằng email/mật khẩu. Trả về Access Token trong data và set **HTTP-Only Cookie** `refresh_token`.
- **Quyền truy cập**: **Public**.
- **Request Body**:
  - `email` (EmailStr, Bắt buộc)
  - `password` (String, min 8 ký tự, Bắt buộc)
- **Response** (`BaseResponse[LoginResponse]`):
  - *Set-Cookie*: `refresh_token=<token>; HttpOnly; SameSite=Lax; Path=/`
  ```json
  {
    "success": true, "status_code": 200, "message": "Success",
    "data": {
      "user": { "id": 1, "tenant_id": 1, "email": "...", "full_name": "...", "role_code": "BROKER", "status": "active", "permissions": [{ "code": "listing:read", "resource": "listing", "action": "read" }] },
      "tokens": { "access_token": "eyJ...", "refresh_token": "...", "token_type": "bearer", "expires_in": 3600 }
    }
  }
  ```

#### [POST] `/auth/refresh`
- **Mô tả**: Cấp lại Access Token dùng `refresh_token` trong Cookie.
- **Quyền truy cập**: **Public** (đọc Cookie).
- **Response** (`BaseResponse[LoginResponse]`): Cấu trúc tương tự login.

#### [POST] `/auth/logout`
- **Mô tả**: Đăng xuất, hủy session và xóa Cookie `refresh_token`.
- **Quyền truy cập**: **Public** (đọc Cookie).
- **Response** (`BaseResponse[dict]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "message": "logged out" } }
  ```

#### [POST] `/auth/forgot-password`
- **Mô tả**: Gửi link đặt lại mật khẩu về email.
- **Quyền truy cập**: **Public**.
- **Request Body**: `email` (EmailStr, Bắt buộc).
- **Response** (`BaseResponse[ForgotPasswordResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "message": "If the account exists, a password reset email has been sent." } }
  ```

#### [POST] `/auth/reset-password`
- **Mô tả**: Đặt lại mật khẩu bằng token từ email link.
- **Quyền truy cập**: **Public**.
- **Request Body**:
  - `token` (String, min 16 ký tự, Bắt buộc)
  - `new_password` (String, min 8 ký tự, Bắt buộc)
- **Response** (`BaseResponse[ResetPasswordResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "message": "Password has been reset successfully." } }
  ```

#### [GET] `/auth/me`
- **Mô tả**: Lấy thông tin user hiện tại từ Bearer Token.
- **Quyền truy cập**: **Authenticated**.
- **Response** (`BaseResponse[UserPublic]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "id": 1, "email": "...", "full_name": "...", "tenant_id": 1, "status": "active", "role_id": 2, "role_code": "BROKER" } }
  ```

#### [GET] `/auth/me/permission-check`
- **Mô tả**: Endpoint demo kiểm tra RBAC Guard — kiểm tra quyền `user:read`.
- **Quyền truy cập**: **Authenticated** + quyền `user:read`.
- **Response** (`BaseResponse[dict]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "message": "permission granted for user@example.com" } }
  ```

#### [GET] `/auth/me/owner-check`
- **Mô tả**: Endpoint demo kiểm tra Ownership Guard.
- **Quyền truy cập**: **Authenticated**.
- **Query Parameters**: `owner_user_id` (Integer, Bắt buộc)
- **Response** (`BaseResponse[dict]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "message": "ownership granted for user@example.com" } }
  ```

#### [POST] `/auth/me/change-password`
- **Mô tả**: Đổi mật khẩu tài khoản của chính user đang đăng nhập. Xác minh mật khẩu cũ (`current_password`) trước khi đặt mật khẩu mới. Sau khi đổi thành công, **tất cả phiên đăng nhập khác bị thu hồi** (forced re-login trên thiết bị khác).
- **Quyền truy cập**: **Authenticated** (Chỉ cần Bearer Token — không cần quyền `user:update`).
- **Request Body** (`ChangePasswordRequest`):
  - `current_password` (SecretStr, min 8 ký tự, Bắt buộc): Mật khẩu hiện tại.
  - `new_password` (SecretStr, min 8 ký tự, Bắt buộc): Mật khẩu mới (phải khác mật khẩu cũ).
- **Response** (`BaseResponse[ChangePasswordResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "message": "Password changed successfully." } }
  ```
- **Lỗi có thể xảy ra**:
  - `401` — Mật khẩu hiện tại không đúng.
  - `422` — `new_password` giống `current_password`.

---

### 3.3 Quản lý Người dùng (`/users`)

> Tất cả endpoint yêu cầu Tenant context và xác thực.

#### [GET] `/users`
- **Mô tả**: Liệt kê toàn bộ user trong Tenant (phân trang).
- **Quyền truy cập**: **Authenticated** + quyền `user:read`.
- **Query Parameters**:
  - `limit` (Integer, mặc định: 50, 1-100)
  - `offset` (Integer, mặc định: 0)
- **Response** (`BaseResponse[UserListResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "items": [{ "id": 1, "email": "...", "full_name": "...", "tenant_id": 1, "status": "active", "role_id": 2, "role_code": "BROKER" }], "total": 5, "limit": 50, "offset": 0 } }
  ```

#### [POST] `/users`
- **Mô tả**: Tạo mới user trong Tenant (dành cho Admin).
- **Quyền truy cập**: **Authenticated** + quyền `user:create`.
- **Request Body** (`UserCreate`):
  - `email` (EmailStr, Bắt buộc)
  - `full_name` (String, Bắt buộc)
  - `password` (String, min 8 ký tự, Bắt buộc)
  - `role_id` (Integer, Tùy chọn): ID vai trò cần gán.
  - `phone` (String, Tùy chọn)
- **Response** (`BaseResponse[UserPublic]`): Chi tiết user vừa tạo.

#### [POST] `/users/import-excel`
- **Mô tả**: Import hàng loạt user từ file Excel (multipart/form-data).
- **Quyền truy cập**: **Authenticated** + quyền `user:create`.
- **Request**: `file` (UploadFile, Bắt buộc) — file Excel.
- **Response** (`BaseResponse[UserImportResponse]`): Tổng số hàng xử lý, số thành công, số thất bại.

#### [GET] `/users/{user_id}`
- **Mô tả**: Xem chi tiết một user.
- **Quyền truy cập**: **Authenticated** + quyền `user:read`.
- **Path Parameters**: `user_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[UserPublic]`): Chi tiết user.

#### [PATCH] `/users/{user_id}`
- **Mô tả**: Cập nhật thông tin user (email, tên, trạng thái, vai trò).
- **Quyền truy cập**: **Authenticated** + quyền `user:update`.
- **Path Parameters**: `user_id` (Integer, Bắt buộc).
- **Request Body** (`UserUpdate`): Các trường tương tự `UserCreate` nhưng tùy chọn.
- **Response** (`BaseResponse[UserPublic]`): Dữ liệu user sau cập nhật.

#### [DELETE] `/users/{user_id}`
- **Mô tả**: Xóa mềm user (ghi `deleted_at`).
- **Quyền truy cập**: **Authenticated** + quyền `user:delete`.
- **Path Parameters**: `user_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[UserPublic]`): Dữ liệu user bị xóa.

---

### 3.4 Quản lý Vai trò (`/roles`)

#### [GET] `/roles`
- **Mô tả**: Liệt kê tất cả vai trò trong Tenant (vai trò hệ thống lên trước).
- **Quyền truy cập**: **Authenticated** + quyền `role:read`.
- **Response** (`BaseResponse[list[RolePublic]]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": [{ "id": 1, "tenant_id": 1, "code": "BROKER", "name": "Môi giới", "description": "...", "is_system": true, "created_at": "...", "updated_at": "..." }] }
  ```

#### [GET] `/roles/me`
- **Mô tả**: Xem vai trò và danh sách quyền hạn chi tiết của user đang đăng nhập.
- **Quyền truy cập**: **Authenticated** (mọi user).
- **Response** (`BaseResponse[dict]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "id": 1, "email": "...", "full_name": "...", "tenant_id": 1, "status": "active", "role_id": 2, "role_code": "BROKER", "permissions": [{ "code": "listing:read", "resource": "listing", "action": "read" }] } }
  ```

#### [GET] `/roles/users/{user_id}`
- **Mô tả**: Xem vai trò và quyền hạn của một user bất kỳ trong cùng Tenant.
- **Quyền truy cập**: **Authenticated**. Người gọi phải là admin hoặc chính user đó.
- **Path Parameters**: `user_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[dict]`): Cấu trúc tương tự `/roles/me`.

#### [GET] `/roles/{role_id}`
- **Mô tả**: Xem chi tiết một vai trò theo ID.
- **Quyền truy cập**: **Authenticated** + quyền `role:read`.
- **Path Parameters**: `role_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[RolePublic]`): Chi tiết vai trò.

---

### 3.5 Quản lý Bất động sản (`/listings`)

> Tất cả endpoint yêu cầu Tenant context.

#### [GET] `/listings`
- **Mô tả**: Liệt kê danh sách bất động sản theo bộ lọc và phân trang.
- **Quyền truy cập**: **Authenticated** + quyền `listing:read`.
- **Query Parameters** (`ListingListFilters`):
  - `status` (String: `active`, `draft`, `inactive`, Tùy chọn)
  - `keyword` (String, Tùy chọn)
  - `min_price` / `max_price` (Float, Tùy chọn)
  - `min_area` / `max_area` (Float, Tùy chọn)
  - `property_type` (String, Tùy chọn)
  - `listing_type` (String, Tùy chọn)
  - `limit` (Integer, mặc định: 20, 1-100)
  - `offset` (Integer, mặc định: 0)
- **Response** (`BaseResponse[ListingListResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "items": [{ "id": 1, "tenant_id": 1, "title": "...", "price": 6850000000.0, "area": 80.0, "listing_type": "sell", "property_type": "house", "status": "active", "address_text": "...", "location_json": {}, "geo": {}, "tags": [], "attributes": {}, "media": [], "source_type": "manual", "source_ref": null, "view_count": 0, "created_by": 1, "updated_by": 1, "owner_user_id": 1, "created_at": "...", "updated_at": "...", "deleted_at": null }], "total": 120, "limit": 20, "offset": 0 } }
  ```

#### [POST] `/listings`
- **Mô tả**: Thêm mới một bất động sản.
- **Quyền truy cập**: **Authenticated** + quyền `listing:create`.
- **Request Body** (`ListingCreate`):
  - `title` (String, max 255, Bắt buộc)
  - `listing_type` (String, max 50, Bắt buộc)
  - `property_type` (String, max 100, Bắt buộc)
  - `description`, `address_text`, `source_ref` (String, Tùy chọn)
  - `price`, `area` (Float, >= 0, mặc định 0.0)
  - `status` (String: `active`/`draft`/`inactive`, mặc định `draft`)
  - `location_json`, `geo`, `attributes` (Object, Tùy chọn)
  - `tags`, `media` (Array, Tùy chọn)
- **Response** (`BaseResponse[ListingResponse]`): Chi tiết bất động sản vừa tạo.

#### [POST] `/listings/import-json`
- **Mô tả**: Import hàng loạt bất động sản từ payload JSON.
- **Quyền truy cập**: **Authenticated** + quyền `listing:create`.
- **Request Body** (`ListingImportRequest`):
  - `source_type` (String, mặc định `"crawl"`)
  - `replace_existing` (Boolean, mặc định `false`)
  - `items` (Array of `ListingImportItem`, Tùy chọn)
  - `raw_items` (Array of Object, Tùy chọn) — phải truyền ít nhất `items` hoặc `raw_items`.
- **Response** (`BaseResponse[ListingImportResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "job": { "id": 1, "source_type": "crawl", "status": "completed", "total_rows": 2, "success_rows": 2, "failed_rows": 0 }, "total_rows": 2, "success_rows": 2, "failed_rows": 0, "skipped_rows": 0, "results": [] } }
  ```

#### [POST] `/listings/import-excel`
- **Mô tả**: Upload file Excel để import danh sách bất động sản.
- **Quyền truy cập**: **Authenticated** + quyền `listing:create`.
- **Request**: `multipart/form-data`
  - `file` (UploadFile, Bắt buộc)
  - `source_type` (Query, String, mặc định `"crawl"`)
  - `replace_existing` (Query, Boolean, mặc định `false`)
  - `sheet_name` (Query, String, Tùy chọn)
- **Response** (`BaseResponse[ListingImportResponse]`): Tương tự import-json.

#### [GET] `/listings/{listing_id}`
- **Mô tả**: Xem chi tiết một bất động sản.
- **Quyền truy cập**: **Authenticated** + quyền `listing:read`.
- **Path Parameters**: `listing_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ListingResponse]`).

#### [PATCH] `/listings/{listing_id}`
- **Mô tả**: Cập nhật thông tin bất động sản. Broker chỉ cập nhật được bất động sản của mình.
- **Quyền truy cập**: **Authenticated** + quyền `listing:update` (Ownership check).
- **Path Parameters**: `listing_id` (Integer, Bắt buộc).
- **Request Body** (`ListingUpdate`): Tương tự `ListingCreate` nhưng tất cả tùy chọn.
- **Response** (`BaseResponse[ListingResponse]`).

#### [PATCH] `/listings/{listing_id}/status`
- **Mô tả**: Cập nhật trạng thái bất động sản.
- **Quyền truy cập**: **Authenticated** + quyền `listing:update` (Ownership check).
- **Path Parameters**: `listing_id` (Integer, Bắt buộc).
- **Request Body** (`ListingStatusUpdate`): `status` (String: `active`/`draft`/`inactive`, Bắt buộc).
- **Response** (`BaseResponse[ListingResponse]`).

#### [DELETE] `/listings/{listing_id}`
- **Mô tả**: Xóa mềm bất động sản (ghi `deleted_at`).
- **Quyền truy cập**: **Authenticated** + quyền `listing:delete` (Ownership check).
- **Path Parameters**: `listing_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ListingResponse]`).

#### [GET] `/listings/import-jobs`
- **Mô tả**: Xem lịch sử Import Job trong Tenant.
- **Quyền truy cập**: **Authenticated** + quyền `listing:read`.
- **Query Parameters**: `limit` (Integer, mặc định 20), `offset` (Integer, mặc định 0).
- **Response** (`BaseResponse[list[ImportJobResponse]]`).

#### [GET] `/listings/import-jobs/{job_id}`
- **Mô tả**: Xem chi tiết một Import Job theo ID.
- **Quyền truy cập**: **Authenticated** + quyền `listing:read`.
- **Path Parameters**: `job_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ImportJobResponse]`): Trạng thái Job (`pending`, `processing`, `completed`, `failed`).

---

### 3.6 Quản lý Khách hàng CRM (`/clients`)

> Tất cả endpoint yêu cầu Tenant context.

#### [GET] `/clients`
- **Mô tả**: Liệt kê khách hàng trong Tenant (Broker chỉ thấy khách của mình).
- **Quyền truy cập**: **Authenticated** + quyền `client:read`.
- **Query Parameters** (`ClientListFilters`):
  - `status` (String: `new`/`qualified`/`contacted`/`closed`/`archived`, Tùy chọn)
  - `keyword` (String, Tùy chọn)
  - `phone` / `email` (String, Tùy chọn)
  - `limit` (Integer, mặc định: 20)
  - `offset` (Integer, mặc định: 0)
  - `sort_by` (String: `created_at`/`updated_at`/`full_name`, mặc định `created_at`)
  - `sort_order` (String: `asc`/`desc`, mặc định `desc`)
- **Response** (`BaseResponse[ClientListResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "items": [{ "id": 1, "tenant_id": 1, "broker_user_id": 1, "full_name": "...", "phone": "...", "email": "...", "customer_type": "buyer", "goal_type": "buy", "budget_min": 5000000000.0, "budget_max": 7000000000.0, "status": "new", "summary": "...", "preference_json": {}, "interaction_json": {}, "created_at": "...", "updated_at": "...", "deleted_at": null }], "total": 15, "limit": 20, "offset": 0 } }
  ```

#### [POST] `/clients`
- **Mô tả**: Tạo khách hàng mới. `broker_user_id` tự động gán bằng user đang đăng nhập.
- **Quyền truy cập**: **Authenticated** + quyền `client:create`.
- **Request Body** (`ClientCreate`):
  - `full_name` (String, max 255, Bắt buộc)
  - `phone` (String, max 30, Tùy chọn)
  - `email` (EmailStr, Tùy chọn)
  - `customer_type` (String, mặc định `"buyer"`)
  - `goal_type` (String, mặc định `"buy"`)
  - `budget_min` / `budget_max` (Float, >= 0, Tùy chọn)
  - `status` (String: `new`/`qualified`/`contacted`/`closed`/`archived`, mặc định `new`)
  - `summary` (String, Tùy chọn)
  - `preference_json` / `interaction_json` (Object, Tùy chọn)
- **Response** (`BaseResponse[ClientResponse]`).

#### [GET] `/clients/{client_id}`
- **Mô tả**: Xem chi tiết khách hàng.
- **Quyền truy cập**: **Authenticated** + quyền `client:read` (Ownership check).
- **Path Parameters**: `client_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ClientResponse]`).

#### [PATCH] `/clients/{client_id}`
- **Mô tả**: Cập nhật thông tin khách hàng.
- **Quyền truy cập**: **Authenticated** + quyền `client:update` (Ownership check).
- **Path Parameters**: `client_id` (Integer, Bắt buộc).
- **Request Body** (`ClientUpdate`): Tương tự `ClientCreate`, tất cả tùy chọn.
- **Response** (`BaseResponse[ClientResponse]`).

#### [DELETE] `/clients/{client_id}`
- **Mô tả**: Xóa mềm khách hàng.
- **Quyền truy cập**: **Authenticated** + quyền `client:delete` (Ownership check).
- **Path Parameters**: `client_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ClientResponse]`).

#### [GET] `/clients/{client_id}/listings`
- **Mô tả**: Lấy danh sách tin đăng đã gửi cho khách hàng.
- **Quyền truy cập**: **Authenticated** + quyền `client:read` (Ownership check).
- **Path Parameters**: `client_id` (Integer, Bắt buộc).
- **Query Parameters**: `limit` (Integer, mặc định 50), `offset` (Integer, mặc định 0).
- **Response** (`BaseResponse[list[ClientSentListingResponse]]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": [{ "id": 1, "tenant_id": 1, "client_id": 1, "listing_id": 10, "broker_user_id": 1, "message": "...", "status": "sent", "created_at": "..." }] }
  ```

#### [GET] `/clients/{client_id}/listings/{listing_id}`
- **Mô tả**: Kiểm tra xem một tin đăng đã được gửi cho khách hàng chưa.
- **Quyền truy cập**: **Authenticated** + quyền `client:read` (Ownership check).
- **Path Parameters**: `client_id`, `listing_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[dict]`): `{ "data": { "already_sent": true } }`

#### [POST] `/clients/{client_id}/listings/{listing_id}`
- **Mô tả**: Liên kết / gửi tin đăng cho khách hàng. Ghi vào bảng `client_listings`.
- **Quyền truy cập**: **Authenticated** + quyền `client:update` (Ownership check).
- **Path Parameters**: `client_id`, `listing_id` (Integer, Bắt buộc).
- **Query Parameters**: `message` (String, Tùy chọn).
- **Response** (`BaseResponse[ClientListingLinkResponse]`): `{ "data": { "already_linked": true, "client_listing_id": 12 } }`

#### [DELETE] `/clients/{client_id}/listings/{listing_id}`
- **Mô tả**: Gỡ liên kết tin đăng đã gửi.
- **Quyền truy cập**: **Authenticated** + quyền `client:update` (Ownership check).
- **Path Parameters**: `client_id`, `listing_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[dict]`): `{ "data": { "deleted": true } }`

#### [GET] `/clients/{client_id}/context`
- **Mô tả**: Lấy hồ sơ ngữ cảnh thu gọn của khách hàng để đưa vào chat AI.
- **Quyền truy cập**: **Authenticated** + quyền `client:read` (Ownership check).
- **Path Parameters**: `client_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ClientContextResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "summary": "...", "preference_json": {}, "interaction_json": {}, "recent_listings": [] } }
  ```

#### [GET] `/clients/{client_id}/timeline`
- **Mô tả**: Xem dòng thời gian các sự kiện tương tác của khách hàng.
- **Quyền truy cập**: **Authenticated** + quyền `client:read` (Ownership check).
- **Path Parameters**: `client_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ClientTimelineResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "events": [{ "type": "call", "content": "...", "actor_user_id": 1, "tenant_id": 1, "client_id": 1, "created_at": "...", "metadata": {} }], "total": 1 } }
  ```

#### [POST] `/clients/{client_id}/interactions`
- **Mô tả**: Ghi nhận tương tác mới với khách hàng vào Timeline.
- **Quyền truy cập**: **Authenticated** + quyền `client:update` (Ownership check).
- **Path Parameters**: `client_id` (Integer, Bắt buộc).
- **Request Body** (`ClientInteractionCreate`):
  - `type` (String, Bắt buộc): `note`, `call`, `email`, `message`, `follow_up`.
  - `content` (String, 1-5000 ký tự, Bắt buộc).
  - `metadata` (Object, Tùy chọn).
- **Response** (`BaseResponse[ClientResponse]`).

---

### 3.7 Tìm kiếm AI (`/search`)

> Tất cả endpoint yêu cầu Tenant context.

#### [POST] `/search`
- **Mô tả**: Tìm kiếm BDS kết hợp NLP + bộ lọc thuộc tính. Phân tích intent từ `query_text`, tự động áp dụng bộ lọc và trả về listing phù hợp.
- **Quyền truy cập**: **Authenticated** + quyền `search:read`.
- **Request Body** (`SearchRequest`):
  - `query_text` (String, max 2000, mặc định `""`)
  - `client_id` (Integer, Tùy chọn)
  - `session_id` (Integer, Tùy chọn)
  - `intent` (String, max 100, Tùy chọn)
  - Bộ lọc kế thừa `SearchFilters` (tùy chọn): `status`, `listing_type`, `property_type`, `min_price`, `max_price`, `min_area`, `max_area`, `location_json`, `tag`, `min_front`, `max_front`, `min_room`, `max_room`, `min_toilet`, `max_toilet`, `min_floor`, `max_floor`, `limit` (mặc định 20), `offset` (mặc định 0), `sort_by`, `sort_order`.
- **Response** (`BaseResponse[SearchResult]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "items": [{ "id": 10, "tenant_id": 1, "title": "...", "price": 2850000000.0, "area": 65.0, "listing_type": "sell", "property_type": "apartment", "status": "active", "address_text": "...", "created_at": "...", "updated_at": "...", "deleted_at": null }], "total": 1, "limit": 20, "offset": 0, "query_text": "...", "search_query_id": 102, "applied_filters": { "listing_type": "sell", "max_price": 3000000000.0 } } }
  ```

#### [POST] `/search/feedback`
- **Mô tả**: Ghi nhận phản hồi của user với kết quả tìm kiếm (click, save, dismiss, not_relevant). Làm dữ liệu huấn luyện AI.
- **Quyền truy cập**: **Authenticated** + quyền `search:create`.
- **Request Body** (`SearchFeedbackRequest`):
  - `search_query_id` (Integer, >= 1, Bắt buộc)
  - `listing_id` (Integer, >= 1, Tùy chọn)
  - `feedback_type` (String, Bắt buộc): `click`, `save`, `dismiss`, `not_relevant`.
- **Response** (`BaseResponse[SearchFeedbackResult]`): `{ "data": { "saved": 1 } }`

---

### 3.8 AI Copilot Chat (`/chat`)

> Tất cả endpoint yêu cầu Tenant context.

#### [GET] `/chat/sessions`
- **Mô tả**: Liệt kê tất cả phiên chat AI của Broker hiện tại.
- **Quyền truy cập**: **Authenticated** + quyền `chat:read`.
- **Query Parameters**: `limit` (Integer, mặc định 20, 1-100), `offset` (Integer, mặc định 0).
- **Response** (`BaseResponse[ChatSessionListResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "items": [{ "id": 5, "tenant_id": 1, "broker_user_id": 1, "client_id": 1, "title": "...", "status": "active", "summary_text": "...", "context_json": {}, "created_at": "...", "updated_at": "..." }], "total": 1, "limit": 20, "offset": 0 } }
  ```

#### [POST] `/chat/sessions`
- **Mô tả**: Tạo phiên chat mới. Có thể gắn `client_id` để AI tự nạp hồ sơ khách.
- **Quyền truy cập**: **Authenticated** + quyền `chat:create`.
- **Request Body** (`ChatSessionCreate`):
  - `title` (String, max 255, Tùy chọn)
  - `client_id` (Integer, Tùy chọn)
  - `context_json` (Object, Tùy chọn)
- **Response** (`BaseResponse[ChatSessionResponse]`).

#### [GET] `/chat/sessions/{session_id}`
- **Mô tả**: Xem chi tiết một phiên chat.
- **Quyền truy cập**: **Authenticated** + quyền `chat:read` (Ownership check).
- **Path Parameters**: `session_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ChatSessionResponse]`).

#### [PATCH] `/chat/sessions/{session_id}`
- **Mô tả**: Cập nhật tiêu đề phiên chat hoặc thay đổi khách hàng liên kết.
- **Quyền truy cập**: **Authenticated** + quyền `chat:update` (Ownership check).
- **Path Parameters**: `session_id` (Integer, Bắt buộc).
- **Request Body** (`ChatSessionUpdate`):
  - `title` (String, max 255, Tùy chọn)
  - `client_id` (Integer, Tùy chọn)
- **Response** (`BaseResponse[ChatSessionResponse]`).

#### [DELETE] `/chat/sessions/{session_id}`
- **Mô tả**: Xóa phiên chat và toàn bộ tin nhắn bên trong.
- **Quyền truy cập**: **Authenticated** + quyền `chat:delete` (Ownership check).
- **Path Parameters**: `session_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[bool]`): `{ "data": true }`

#### [GET] `/chat/sessions/{session_id}/messages`
- **Mô tả**: Tải lịch sử tin nhắn trong phiên chat.
- **Quyền truy cập**: **Authenticated** + quyền `chat:read` (Ownership check).
- **Path Parameters**: `session_id` (Integer, Bắt buộc).
- **Query Parameters**: `limit` (Integer, mặc định 20, 1-100).
- **Response** (`BaseResponse[ChatMessageListResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "items": [{ "id": 12, "session_id": 5, "sender_type": "user", "sender_user_id": 1, "message_type": "text", "content": "...", "meta_data": {}, "created_at": "..." }, { "id": 13, "session_id": 5, "sender_type": "assistant", "sender_user_id": null, "message_type": "text", "content": "...", "meta_data": { "model_name": "gemini-1.5-pro", "latency_ms": 1120 }, "created_at": "..." }], "total": 2 } }
  ```

#### [POST] `/chat/messages/ai`
- **Mô tả**: **Cổng gọi AI Orchestrator.** Nhận tin nhắn, kích hoạt luồng LangGraph (Gemini + Vector Search + Mem0). Tự động lưu tin nhắn, kích hoạt Background Thread cập nhật bộ nhớ dài hạn và tóm tắt.
- **Quyền truy cập**: **Authenticated** + quyền `chat:create` (Ownership check trên Session).
- **Request Body** (`ChatMessageCreate`):
  - `session_id` (Integer, >= 1, Bắt buộc)
  - `content` (String, 1-12000 ký tự, Bắt buộc)
  - `message_type` (String, mặc định `"text"`)
  - `meta_data` (Object, Tùy chọn)
- **Response** (`BaseResponse[ChatMessageResponse]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": { "id": 14, "session_id": 5, "sender_type": "assistant", "sender_user_id": null, "message_type": "text", "content": "...", "meta_data": { "model_name": "gemini-1.5-pro", "latency_ms": 1380, "search_query_id": 105 }, "created_at": "..." } }
  ```

#### [GET] `/chat/sessions/{session_id}/memories`
- **Mô tả**: Xem danh sách bộ nhớ dài hạn (Facts) mà AI tự động trích xuất từ hội thoại qua Mem0/Qdrant.
- **Quyền truy cập**: **Authenticated** + quyền `chat:read` (Ownership check).
- **Path Parameters**: `session_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[list[dict]]`):
  ```json
  { "success": true, "status_code": 200, "message": "Success", "data": [{ "id": "mem_fac_11abc", "text": "Khách hàng muốn có sân đỗ ô tô", "created_at": "..." }] }
  ```

#### [DELETE] `/chat/memories/{memory_id}`
- **Mô tả**: Xóa một Fact bộ nhớ dài hạn bị AI trích xuất sai.
- **Quyền truy cập**: **Authenticated** + quyền `chat:delete`.
- **Path Parameters**: `memory_id` (String, Bắt buộc).
- **Response** (`BaseResponse[bool]`): `{ "data": true }`

#### [POST] `/chat/sessions/{session_id}/reset-memory`
- **Mô tả**: Reset bộ nhớ ngắn hạn của phiên chat (xóa summary và reset biến đếm).
- **Quyền truy cập**: **Authenticated** + quyền `chat:update` (Ownership check).
- **Path Parameters**: `session_id` (Integer, Bắt buộc).
- **Response** (`BaseResponse[ChatSessionResponse]`).

---

## 4. Lưu ý quan trọng cho Frontend

1. **JWT Token**: Gắn `Authorization: Bearer <access_token>` cho tất cả API ngoại trừ nhóm `/auth` công khai và `/health`.
2. **HTTP-Only Cookie**: API `/auth/login` và `/auth/refresh` tự set cookie `refresh_token`. Bật `{ withCredentials: true }` ở Axios hoặc tương đương để gửi cookie.
3. **Tenant Context**: Tài khoản phải có `tenant_id` hợp lệ. Nếu không, Listing/Client/Search/Chat/User sẽ báo lỗi Tenant Mismatch.
4. **Bọc BaseResponse**: Mọi dữ liệu nằm trong `.data`. Truy cập `response.data.data.items` hoặc `response.data.data` tùy endpoint.
5. **PATCH chỉ gửi trường thay đổi**: Với các endpoint PATCH, chỉ truyền các trường cần cập nhật, không cần gửi toàn bộ object.
6. **Health check response khác chuẩn**: `/health` trả về `HealthResponse` trực tiếp, không bọc `BaseResponse`. HTTP 503 khi có lỗi nghiêm trọng.

---

## 5. Bảng tổng hợp nhanh

| Router | Prefix | Số endpoint | Ghi chú |
|--------|--------|-------------|--------|
| health | `/health` | 1 | Public, response riêng |
| auth | `/auth` | 10 | 5 Public + 5 Authenticated |
| users | `/users` | 6 | Cần Tenant context |
| roles | `/roles` | 4 | Cần Tenant context |
| listings | `/listings` | 10 | Cần Tenant context |
| clients | `/clients` | 11 | Cần Tenant context |
| search | `/search` | 2 | Cần Tenant context |
| chat | `/chat` | 9 | Cần Tenant context |
| **Tổng** | | **53** | |
