# API & Function Inventory - Realtor AI Copilot MVP (Thực Tế Dự Án)

Tài liệu này cung cấp danh sách đầy đủ, chi tiết và chính xác nhất về các API hiện có trong dự án backend Realtor AI Copilot (`app/api/routers`). Tài liệu được thiết kế nhằm giúp đội ngũ phát triển Frontend (FE) nắm rõ cấu trúc request, response, phương thức xác thực và phân quyền truy cập (RBAC) để tích hợp một cách chuẩn xác nhất.

---

## 1. Cấu trúc Response chuẩn (API Wrapper)

Tất cả các API trong hệ thống (ngoại trừ các endpoint phục vụ tĩnh hoặc luồng đặc biệt) đều sử dụng một cấu trúc phản hồi JSON nhất quán.

### 1.1 Phản hồi thành công (BaseResponse)
Khi API xử lý thành công (Status code `2xx`), kết quả trả về luôn có dạng:

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": { ... }
}
```
*   `success`: Luôn là `true`.
*   `status_code`: Mã HTTP status tương ứng (200, 201, v.v.).
*   `message`: Thông điệp tóm tắt (Mặc định: `"Success"`).
*   `data`: Dữ liệu phản hồi thực tế từ API. Trường này có thể là Object, Array, hoặc `null` nếu không có dữ liệu trả về.

### 1.2 Phản hồi lỗi (JSONResponse)
Khi có lỗi xảy ra (Status code `4xx`, `5xx`), hệ thống trả về cấu trúc lỗi tiêu chuẩn:

```json
{
  "success": false,
  "status_code": 400,
  "message": "Thông tin mô tả lỗi chi tiết cho client",
  "details": { ... }
}
```
*   `success`: Luôn là `false`.
*   `status_code`: Mã HTTP status lỗi (400, 401, 403, 404, 500, v.v.).
*   `message`: Mô tả ngắn gọn về lỗi.
*   `details`: Chi tiết lỗi kỹ thuật (Ví dụ: danh sách các trường validation thất bại từ Pydantic).

---

## 2. Phương thức xác thực & Cơ chế Tenant Isolation (RBAC)

### 2.1 Cơ chế xác thực (Authentication)
*   Hệ thống sử dụng cơ chế **Bearer Token JWT** làm phương thức xác thực chính.
*   FE cần truyền Header `Authorization: Bearer <access_token>` trong mọi request yêu cầu quyền đăng nhập.
*   Đối với các endpoint như làm mới token (`/auth/refresh`) và đăng xuất (`/auth/logout`), hệ thống sẽ đọc trực tiếp `refresh_token` từ **HTTP-Only Cookie**.

### 2.2 Cơ chế cô lập Tenant (Tenant Isolation)
*   Hầu hết các tài nguyên nghiệp vụ (Listing, Client, Chat, Search) đều yêu cầu ngữ cảnh Tenant để cô lập dữ liệu.
*   Các router này được cấu hình dependency `get_tenant_context` ở cấp độ Router.
*   Hệ thống sẽ kiểm tra trạng thái hoạt động của User và tự động lấy `tenant_id` từ đối tượng User đang đăng nhập để lọc dữ liệu tương ứng. User thuộc tenant nào chỉ có thể xem/thao tác dữ liệu của tenant đó.

### 2.3 Phân quyền dựa trên vai trò (RBAC Guard & Ownership)
Hệ thống kết hợp 2 lớp bảo vệ quyền truy cập:
1.  **RBAC Guard**: Kiểm tra xem vai trò của User có chứa quyền hạn cụ thể cho resource đó không thông qua dependency `permission_guard(resource, action)`.
    *   Ví dụ: `@listing_router.post("", dependencies=[Depends(permission_guard("listing", "create"))])`
2.  **Ownership Check (Kiểm tra quyền sở hữu)**: Đối với vai trò `BROKER`, ngoài kiểm tra RBAC, hệ thống còn xác thực xem Broker đó có phải là người tạo hoặc quản lý trực tiếp tài nguyên đó hay không (ở tầng Service).
    *   `SUPER_ADMIN` và `TENANT_ADMIN` có quyền xem và thao tác trên mọi tài nguyên thuộc Tenant (hoặc toàn hệ thống).
    *   `BROKER` chỉ thao tác được trên các Client, Listing hoặc Chat Session do chính mình tạo ra (`owner_user_id` hoặc `broker_user_id` trùng với ID của Broker).

---

## 3. Danh sách API Router đang hoạt động thực tế

### 3.1 Hệ thống Health check (`/health`)
Endpoint công khai dùng để giám sát trạng thái hoạt động của dịch vụ (Health check & DevOps).

#### [GET] `/health`
*   **Mô tả**: Kiểm tra xem dịch vụ Backend còn hoạt động hay không.
*   **Quyền truy cập**: **Public** (Không cần Token).
*   **Request**: Không có parameters.
*   **Response (BaseResponse)**:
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

---

### 3.2 Nhóm Xác thực & Tài khoản (`/auth`)

Các chức năng đăng ký, đăng nhập, cấp lại token, quên mật khẩu và xem thông tin cá nhân.

#### [POST] `/auth/register`
*   **Mô tả**: Đăng ký tài khoản người dùng mới (chưa gắn tenant mặc định).
*   **Quyền truy cập**: **Public**.
*   **Request Body (`RegisterRequest`)**:
    *   `email` (String - EmailStr, Bắt buộc): Email đăng ký.
    *   `password` (String, Bắt buộc, Độ dài tối thiểu: 8): Mật khẩu plain-text.
    *   `full_name` (String, Bắt buộc, Độ dài tối thiểu: 2): Tên đầy đủ hiển thị.
*   **Response (`BaseResponse[RegisterResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "user": {
          "id": 1,
          "tenant_id": null,
          "email": "user@example.com",
          "full_name": "Nguyễn Văn A",
          "role_code": null,
          "status": "active",
          "permissions": []
        },
        "message": "Account created successfully."
      }
    }
    ```

#### [POST] `/auth/login`
*   **Mô tả**: Đăng nhập bằng Email và Mật khẩu. Khi thành công, backend trả về Access Token trong data đồng thời thiết lập **HTTP-Only Cookie** chứa `refresh_token` để tăng tính bảo mật.
*   **Quyền truy cập**: **Public**.
*   **Request Body (`LoginRequest`)**:
    *   `email` (String - EmailStr, Bắt buộc)
    *   `password` (String, Bắt buộc, Độ dài tối thiểu: 8)
*   **Response (`BaseResponse[LoginResponse]`)**:
    *   *Set-Cookie*: `refresh_token=<token>; HttpOnly; Secure=False; SameSite=Lax; Path=/; Max-Age=<expires_in>`
    *   *Body JSON*:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "user": {
          "id": 1,
          "tenant_id": 1,
          "email": "user@example.com",
          "full_name": "Nguyễn Văn A",
          "role_code": "BROKER",
          "status": "active",
          "permissions": [
            {
              "code": "listing:read",
              "resource": "listing",
              "action": "read"
            }
          ]
        },
        "tokens": {
          "access_token": "eyJhbGciOi...",
          "refresh_token": "refresh_token_string...",
          "token_type": "bearer",
          "expires_in": 3600
        }
      }
    }
    ```

#### [POST] `/auth/refresh`
*   **Mô tả**: Làm mới Access Token khi hết hạn mà không bắt người dùng đăng nhập lại. Backend tự động lấy `refresh_token` từ Cookie gửi lên.
*   **Quyền truy cập**: **Public** (Đọc cookie `refresh_token`).
*   **Request Headers**: Cookie chứa `refresh_token`.
*   **Response (`BaseResponse[LoginResponse]`)**: Cấp cặp token mới tương tự như response `/auth/login`.

#### [POST] `/auth/logout`
*   **Mô tả**: Đăng xuất tài khoản, hủy bỏ session hiện tại và xóa cookie `refresh_token`.
*   **Quyền truy cập**: **Public** (Đọc cookie `refresh_token`).
*   **Request Headers**: Cookie chứa `refresh_token`.
*   **Response (`BaseResponse[dict[str, str]]`)**:
    *   *Set-Cookie*: Xóa cookie `refresh_token` (`Max-Age=0`).
    *   *Body JSON*:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "message": "logged out"
      }
    }
    ```

#### [POST] `/auth/forgot-password`
*   **Mô tả**: Yêu cầu link đặt lại mật khẩu gửi về email đăng ký.
*   **Quyền truy cập**: **Public**.
*   **Request Body (`ForgotPasswordRequest`)**:
    *   `email` (String - EmailStr, Bắt buộc)
*   **Response (`BaseResponse[ForgotPasswordResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "message": "If the account exists, a password reset email has been sent."
      }
    }
    ```

#### [POST] `/auth/reset-password`
*   **Mô tả**: Đặt lại mật khẩu mới sử dụng token được cung cấp từ email link.
*   **Quyền truy cập**: **Public**.
*   **Request Body (`ResetPasswordRequest`)**:
    *   `token` (String, Bắt buộc, Độ dài tối thiểu: 16)
    *   `new_password` (String, Bắt buộc, Độ dài tối thiểu: 8, dạng mật khẩu bảo mật)
*   **Response (`BaseResponse[ResetPasswordResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "message": "Password has been reset successfully."
      }
    }
    ```

#### [GET] `/auth/me`
*   **Mô tả**: Lấy thông tin chi tiết của người dùng hiện tại đang đăng nhập.
*   **Quyền truy cập**: **Authenticated User** (Yêu cầu Header Bearer Token).
*   **Request Headers**: `Authorization: Bearer <access_token>`
*   **Response (`BaseResponse[UserPublic]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "id": 1,
        "email": "user@example.com",
        "full_name": "Nguyễn Văn A",
        "tenant_id": 1,
        "status": "active",
        "role_id": 2,
        "role_code": "BROKER"
      }
    }
    ```

#### [GET] `/auth/me/permission-check`
*   **Mô tả**: Endpoint chạy thử để kiểm tra cơ chế kiểm soát quyền (RBAC Guard).
*   **Quyền truy cập**: **Authenticated User** + Vai trò phải được gán quyền `read` trên tài nguyên `user`.
*   **Response (BaseResponse)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "message": "permission granted for user@example.com"
      }
    }
    ```

#### [GET] `/auth/me/owner-check`
*   **Mô tả**: Endpoint chạy thử để kiểm tra cơ chế kiểm tra quyền sở hữu (Ownership Guard). Chỉ cho phép nếu user hiện tại là chủ sở hữu của tài nguyên (`owner_user_id`) hoặc có quyền quản trị như `TENANT_ADMIN`, `SUPER_ADMIN`.
*   **Quyền truy cập**: **Authenticated User** + Kiểm tra quyền sở hữu.
*   **Query Parameters**:
    *   `owner_user_id` (Integer, Bắt buộc): ID của user chủ sở hữu tài nguyên để đối chiếu.
*   **Response (BaseResponse)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "message": "ownership granted for user@example.com"
      }
    }
    ```

---

### 3.3 Nhóm Quản lý Vai trò (`/roles`)

Xem thông tin về các vai trò (roles) và danh sách quyền hạn đi kèm của người dùng.

#### [GET] `/roles`
*   **Mô tả**: Lấy danh sách toàn bộ vai trò hiện có trong Tenant, ưu tiên xếp vai trò hệ thống (`is_system`) lên trước.
*   **Quyền truy cập**: **Authenticated User** + Quyền truy cập `role:read`.
*   **Response (`BaseResponse[list[RolePublic]]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": [
        {
          "id": 1,
          "tenant_id": 1,
          "code": "BROKER",
          "name": "Môi giới",
          "description": "Nhân viên môi giới bất động sản",
          "is_system": true,
          "created_at": "2026-05-21T10:00:00Z",
          "updated_at": "2026-05-21T10:00:00Z"
        }
      ]
    }
    ```

#### [GET] `/roles/me`
*   **Mô tả**: Xem thông tin vai trò và danh sách toàn bộ quyền hạn (permissions) chi tiết của chính người dùng đang đăng nhập.
*   **Quyền truy cập**: **Authenticated User** (Mọi user đều gọi được).
*   **Response (`BaseResponse[dict]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "id": 1,
        "email": "user@example.com",
        "full_name": "Nguyễn Văn A",
        "tenant_id": 1,
        "status": "active",
        "role_id": 2,
        "role_code": "BROKER",
        "permissions": [
          {
            "code": "listing:read",
            "resource": "listing",
            "action": "read"
          },
          {
            "code": "listing:create",
            "resource": "listing",
            "action": "create"
          }
        ]
      }
    }
    ```

#### [GET] `/roles/users/{user_id}`
*   **Mô tả**: Xem chi tiết vai trò và quyền hạn của một người dùng bất kỳ trong cùng Tenant.
*   **Quyền truy cập**: **Authenticated User**. Người gọi phải là admin (`TENANT_ADMIN`, `SUPER_ADMIN`) hoặc chính người dùng sở hữu `user_id` đó.
*   **Path Parameters**:
    *   `user_id` (Integer, Bắt buộc): ID của người dùng cần kiểm tra.
*   **Response (`BaseResponse[dict]`)**: Cấu trúc dữ liệu tương tự `/roles/me` của đối tượng được truy vấn.

#### [GET] `/roles/{role_id}`
*   **Mô tả**: Xem thông tin chi tiết của một vai trò cụ thể theo ID (phải nằm trong cùng Tenant).
*   **Quyền truy cập**: **Authenticated User** + Quyền truy cập `role:read`.
*   **Path Parameters**:
    *   `role_id` (Integer, Bắt buộc): ID của vai trò.
*   **Response (`BaseResponse[RolePublic]`)**: Trả về object vai trò.

---

### 3.4 Nhóm Quản lý Tin đăng BDS (`/listings`)

Tất cả các endpoint trong nhóm này đều yêu cầu cô lập dữ liệu theo Tenant.

#### [GET] `/listings`
*   **Mô tả**: Lấy danh sách tin đăng bất động sản theo bộ lọc và phân trang.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:read`.
*   **Query Parameters (Bộ lọc `ListingListFilters`)**:
    *   `status` (String: `active`, `draft`, `inactive`, Tùy chọn)
    *   `keyword` (String, Tùy chọn): Từ khóa tìm kiếm tự do.
    *   `min_price` / `max_price` (Float, Tùy chọn): Giới hạn khoảng giá.
    *   `min_area` / `max_area` (Float, Tùy chọn): Giới hạn khoảng diện tích.
    *   `property_type` (String, Tùy chọn): Loại tài sản (ví dụ: `apartment`, `house`, `land`).
    *   `listing_type` (String, Tùy chọn): Hình thức giao dịch (ví dụ: `sell`, `rent`).
    *   `limit` (Integer, Mặc định: 20, Giới hạn: 1 - 100): Số lượng bản ghi trên một trang.
    *   `offset` (Integer, Mặc định: 0): Số lượng bản ghi bỏ qua từ đầu.
*   **Response (`BaseResponse[ListingListResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "items": [
          {
            "id": 1,
            "tenant_id": 1,
            "title": "Nhà phố Lê Văn Quới, Bình Tân",
            "description": "Nhà phố 1 trệt 2 lầu đúc bê tông...",
            "price": 6850000000.0,
            "area": 80.0,
            "listing_type": "sell",
            "property_type": "house",
            "status": "active",
            "address_text": "Lê Văn Quới, Bình Tân, TP.HCM",
            "location_json": {},
            "geo": {},
            "tags": ["nhà phố", "mới xây"],
            "attributes": {
              "floors": 3,
              "rooms": 4,
              "toilets": 4
            },
            "media": [
              {
                "url": "https://example.com/images/listing1.jpg",
                "type": "image"
              }
            ],
            "source_type": "manual",
            "source_ref": null,
            "view_count": 0,
            "created_by": 1,
            "updated_by": 1,
            "owner_user_id": 1,
            "created_at": "2026-05-21T10:00:00Z",
            "updated_at": "2026-05-21T10:00:00Z",
            "deleted_at": null
          }
        ],
        "total": 120,
        "limit": 20,
        "offset": 0
      }
    }
    ```

#### [POST] `/listings`
*   **Mô tả**: Tạo một tin đăng bất động sản mới.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:create`.
*   **Request Body (`ListingCreate`)**:
    *   `title` (String, Bắt buộc, Tối đa 255 ký tự): Tiêu đề tin đăng.
    *   `description` (String, Tùy chọn): Mô tả chi tiết.
    *   `price` (Float, Mặc định: 0.0, `>= 0`): Giá niêm yết (VND).
    *   `area` (Float, Mặc định: 0.0, `>= 0`): Diện tích ($m^2$).
    *   `listing_type` (String, Bắt buộc, Tối đa 50 ký tự): Loại giao dịch (`sell`, `rent`).
    *   `property_type` (String, Bắt buộc, Tối đa 100 ký tự): Phân loại tài sản (`house`, `apartment`, v.v.).
    *   `status` (String: `active`, `draft`, `inactive`, Mặc định: `draft`)
    *   `address_text` (String, Tùy chọn): Địa chỉ hiển thị.
    *   `location_json` (Object, Tùy chọn): Thông tin khu vực (quận, huyện, tỉnh).
    *   `geo` (Object, Tùy chọn): Tọa độ địa lý (kinh độ, vĩ độ).
    *   `tags` (Array of Strings, Tùy chọn): Nhãn phân loại nhanh.
    *   `attributes` (Object, Tùy chọn): Các thông số đặc trưng (phòng ngủ, nhà vệ sinh, số tầng).
    *   `media` (Array of Objects, Tùy chọn): Danh sách ảnh, video đi kèm.
*   **Response (`BaseResponse[ListingResponse]`)**: Trả về dữ liệu chi tiết của tin đăng vừa tạo (giống như object trong danh sách `items`).

#### [POST] `/listings/import-json`
*   **Mô tả**: Đẩy hàng loạt tin đăng bằng dữ liệu định dạng JSON (thường dùng khi sync dữ liệu hoặc import từ crawl tool).
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:create`.
*   **Request Body (`ListingImportRequest`)**:
    *   `source_type` (String, Mặc định: `"crawl"`): Nguồn dữ liệu.
    *   `replace_existing` (Boolean, Mặc định: `false`): Có ghi đè tin cũ trùng mã tham chiếu (`source_ref`) hay không.
    *   `items` (Array of Objects, Tùy chọn): Danh sách tin đăng định dạng `ListingImportItem`.
    *   `raw_items` (Array of Objects, Tùy chọn): Dữ liệu thô chưa qua lọc (Phải truyền tối thiểu `items` hoặc `raw_items`).
*   **Response (`BaseResponse[ListingImportResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "job": {
          "id": 1,
          "tenant_id": 1,
          "created_by": 1,
          "source_type": "crawl",
          "file_url": null,
          "status": "completed",
          "total_rows": 2,
          "success_rows": 2,
          "failed_rows": 0,
          "result_json": {},
          "error_message": null,
          "created_at": "2026-05-21T10:05:00Z",
          "updated_at": "2026-05-21T10:05:05Z"
        },
        "total_rows": 2,
        "success_rows": 2,
        "failed_rows": 0,
        "skipped_rows": 0,
        "results": [
          {
            "index": 0,
            "source_ref": "crawler_web_01",
            "status": "created",
            "listing_id": 5,
            "message": "Imported successfully"
          }
        ]
      }
    }
    ```

#### [POST] `/listings/import-excel`
*   **Mô tả**: Tải tệp tin Excel lên để xử lý import bất động sản bằng background job.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:create`.
*   **Request Format**: **`multipart/form-data`**
    *   `file` (UploadFile, Bắt buộc): File Excel chứa danh sách tin đăng.
    *   `source_type` (Query Param, String, Mặc định: `"crawl"`)
    *   `replace_existing` (Query Param, Boolean, Mặc định: `false`)
    *   `sheet_name` (Query Param, String, Tùy chọn)
*   **Response (`BaseResponse[ListingImportResponse]`)**: Trả về thông tin tiến trình Import Job (tương tự như response import json).

#### [GET] `/listings/{listing_id}`
*   **Mô tả**: Xem thông tin chi tiết một tin đăng bất động sản.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:read`.
*   **Path Parameters**:
    *   `listing_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ListingResponse]`)**: Thông tin chi tiết của tin đăng được truy vấn.

#### [PATCH] `/listings/{listing_id}`
*   **Mô tả**: Cập nhật thông tin chi tiết của tin đăng. Broker chỉ cập nhật được tin đăng do mình quản lý.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `listing_id` (Integer, Bắt buộc)
*   **Request Body (`ListingUpdate`)**: Tất cả các trường tương tự `ListingCreate` nhưng là tùy chọn (chỉ truyền trường cần sửa).
*   **Response (`BaseResponse[ListingResponse]`)**: Dữ liệu tin đăng sau khi cập nhật.

#### [PATCH] `/listings/{listing_id}/status`
*   **Mô tả**: Đổi trạng thái hiển thị của tin đăng. Broker chỉ đổi được tin đăng của mình.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `listing_id` (Integer, Bắt buộc)
*   **Request Body (`ListingStatusUpdate`)**:
    *   `status` (String, Bắt buộc): `active`, `draft`, hoặc `inactive`.
*   **Response (`BaseResponse[ListingResponse]`)**: Dữ liệu tin đăng sau khi đổi trạng thái.

#### [DELETE] `/listings/{listing_id}`
*   **Mô tả**: Xóa mềm tin đăng (Ghi nhận thời gian xóa vào trường `deleted_at`, không xóa vật lý khỏi Database).
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:delete` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `listing_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ListingResponse]`)**: Trả về thông tin tin đăng vừa bị xóa mềm.

#### [GET] `/listings/import-jobs`
*   **Mô tả**: Xem danh sách lịch sử các lượt import dữ liệu trong Tenant.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:read`.
*   **Query Parameters**:
    *   `limit` (Integer, Mặc định: 20)
    *   `offset` (Integer, Mặc định: 0)
*   **Response (`BaseResponse[list[ImportJobResponse]]`)**: Danh sách các lượt Import Job.

#### [GET] `/listings/import-jobs/{job_id}`
*   **Mô tả**: Xem thông tin chi tiết và tiến trình xử lý của một lượt Import Job theo ID.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `listing:read`.
*   **Path Parameters**:
    *   `job_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ImportJobResponse]`)**: Chi tiết trạng thái của Job (`completed`, `processing`, `failed`, v.v.).

---

### 3.5 Nhóm Quản lý Khách hàng (`/clients`)

Tập hợp các API phục vụ cho tính năng CRM của Broker, lưu giữ tương tác và thông tin nhu cầu khách hàng.

#### [GET] `/clients`
*   **Mô tả**: Lấy danh sách khách hàng trong Tenant kèm bộ lọc nâng cao và phân trang.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:read`. Broker thông thường chỉ xem được khách hàng do mình quản lý.
*   **Query Parameters (Bộ lọc `ClientListFilters`)**:
    *   `status` (String: `new`, `qualified`, `contacted`, `closed`, `archived`, Tùy chọn)
    *   `keyword` (String, Tùy chọn): Tìm kiếm theo tên khách hàng.
    *   `phone` / `email` (String, Tùy chọn): Tìm kiếm chính xác số điện thoại / email.
    *   `limit` (Integer, Mặc định: 20)
    *   `offset` (Integer, Mặc định: 0)
    *   `sort_by` (String: `created_at`, `updated_at`, `full_name`, Mặc định: `"created_at"`)
    *   `sort_order` (String: `asc`, `desc`, Mặc định: `"desc"`)
*   **Response (`BaseResponse[ClientListResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "items": [
          {
            "id": 1,
            "tenant_id": 1,
            "broker_user_id": 1,
            "full_name": "Nguyễn Khách Hàng",
            "phone": "0901234567",
            "email": "khachhang@example.com",
            "customer_type": "buyer",
            "goal_type": "buy",
            "budget_min": 5000000000.0,
            "budget_max": 7000000000.0,
            "status": "new",
            "summary": "Tìm nhà mặt phố kinh doanh khu vực Bình Thạnh",
            "preference_json": {
              "districts": ["Bình Thạnh", "Phú Nhuận"],
              "min_bedrooms": 3
            },
            "interaction_json": {
              "last_contact_date": "2026-05-21T09:00:00Z"
            },
            "created_at": "2026-05-21T09:00:00Z",
            "updated_at": "2026-05-21T09:00:00Z",
            "deleted_at": null
          }
        ],
        "total": 15,
        "limit": 20,
        "offset": 0
      }
    }
    ```

#### [POST] `/clients`
*   **Mô tả**: Tạo mới thông tin khách hàng.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:create`. Khi tạo mới, tài khoản của Broker hiện tại sẽ tự động được gán làm `broker_user_id` (người quản lý).
*   **Request Body (`ClientCreate`)**:
    *   `full_name` (String, Bắt buộc, Tối đa 255 ký tự)
    *   `phone` (String, Tùy chọn, Tối đa 30 ký tự)
    *   `email` (String - EmailStr, Tùy chọn)
    *   `customer_type` (String, Mặc định: `"buyer"`, Tối đa 50 ký tự)
    *   `goal_type` (String, Mặc định: `"buy"`, Tối đa 50 ký tự)
    *   `budget_min` / `budget_max` (Float, Tùy chọn, `>= 0`): Ngân sách mong muốn của khách.
    *   `status` (String: `new`, `qualified`, `contacted`, `closed`, `archived`, Mặc định: `"new"`)
    *   `summary` (String, Tùy chọn): Tóm tắt nhu cầu.
    *   `preference_json` (Object, Tùy chọn): Bộ lọc sở thích chi tiết (JSON).
    *   `interaction_json` (Object, Tùy chọn): Nhật ký ghi chú tương tác dạng cấu trúc (JSON).
*   **Response (`BaseResponse[ClientResponse]`)**: Chi tiết thông tin khách hàng vừa tạo.

#### [GET] `/clients/{client_id}`
*   **Mô tả**: Lấy thông tin chi tiết một khách hàng.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:read` (Kiểm tra quyền sở hữu: Broker phải sở hữu khách này).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ClientResponse]`)**: Chi tiết khách hàng được truy vấn.

#### [GET] `/clients/{client_id}/listings`
*   **Mô tả**: Lấy danh sách các tin đăng BDS đã từng được gợi ý hoặc gửi cho khách hàng này.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:read` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
*   **Query Parameters**:
    *   `limit` (Integer, Mặc định: 50)
    *   `offset` (Integer, Mặc định: 0)
*   **Response (`BaseResponse[list[ClientSentListingResponse]]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": [
        {
          "id": 1,
          "tenant_id": 1,
          "client_id": 1,
          "listing_id": 10,
          "broker_user_id": 1,
          "message": "Căn này rất khớp với các tiêu chí phòng ngủ anh cần.",
          "status": "sent",
          "created_at": "2026-05-21T09:30:00Z"
        }
      ]
    }
    ```

#### [GET] `/clients/{client_id}/listings/{listing_id}`
*   **Mô tả**: Kiểm tra xem một tin đăng cụ thể đã từng được gửi cho khách hàng này hay chưa để tránh gửi trùng lặp.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:read` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
    *   `listing_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[dict[str, bool]]`)**:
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

#### [POST] `/clients/{client_id}/listings/{listing_id}`
*   **Mô tả**: Lưu thông tin liên kết khi Broker gửi/đề xuất tin đăng bất động sản cho khách hàng.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` / `listing_id` (Integer, Bắt buộc)
*   **Query Parameters**:
    *   `message` (String, Tùy chọn): Lời nhắn gửi đi cùng với tin đăng.
*   **Response (`BaseResponse[ClientListingLinkResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "already_linked": true,
        "client_listing_id": 12
      }
    }
    ```

#### [DELETE] `/clients/{client_id}/listings/{listing_id}`
*   **Mô tả**: Gỡ bỏ liên kết tin đăng đã gửi ra khỏi lịch sử của khách hàng.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` / `listing_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[dict[str, bool]]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "deleted": true
      }
    }
    ```

#### [GET] `/clients/{client_id}/context`
*   **Mô tả**: Trả về hồ sơ ngữ cảnh thu gọn của khách hàng (gồm tóm tắt nhu cầu, sở thích thô, tương tác thô và lịch sử gửi tin đăng gần đây). Endpoint này đặc biệt quan trọng để FE lấy ngữ cảnh đưa vào khung chat AI.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:read` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ClientContextResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "summary": "Tìm nhà mặt phố kinh doanh khu vực Bình Thạnh",
        "preference_json": {
          "districts": ["Bình Thạnh"]
        },
        "interaction_json": {},
        "recent_listings": [
          {
            "id": 1,
            "tenant_id": 1,
            "client_id": 1,
            "listing_id": 10,
            "broker_user_id": 1,
            "message": "...",
            "status": "sent",
            "created_at": "2026-05-21T09:30:00Z"
          }
        ]
      }
    }
    ```

#### [GET] `/clients/{client_id}/timeline`
*   **Mô tả**: Lấy dòng thời gian các sự kiện tương tác của khách hàng theo thứ tự thời gian.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:read` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ClientTimelineResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "events": [
          {
            "type": "call",
            "content": "Đã gọi điện tư vấn giới thiệu dự án, khách hứa xem vào cuối tuần",
            "actor_user_id": 1,
            "tenant_id": 1,
            "client_id": 1,
            "created_at": "2026-05-21T10:00:00Z",
            "metadata": {
              "call_duration_seconds": 120
            }
          }
        ],
        "total": 1
      }
    }
    ```

#### [POST] `/clients/{client_id}/interactions`
*   **Mô tả**: Ghi nhận một hành động tương tác mới với khách hàng vào dòng lịch sử (Timeline).
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
*   **Request Body (`ClientInteractionCreate`)**:
    *   `type` (String, Bắt buộc): Phân loại tương tác (`note`, `call`, `email`, `message`, `follow_up`).
    *   `content` (String, Bắt buộc, Độ dài: 1 - 5000 ký tự): Nội dung chi tiết cuộc trao đổi hoặc ghi chú.
    *   `metadata` (Object, Tùy chọn): Thuộc tính tùy chọn đi kèm.
*   **Response (`BaseResponse[ClientResponse]`)**: Trả về dữ liệu chi tiết khách hàng sau cập nhật tương tác.

#### [PATCH] `/clients/{client_id}`
*   **Mô tả**: Cập nhật thông tin chi tiết khách hàng.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
*   **Request Body (`ClientUpdate`)**: Tương tự `ClientCreate` nhưng mọi trường đều là tùy chọn.
*   **Response (`BaseResponse[ClientResponse]`)**: Dữ liệu khách hàng sau khi cập nhật.

#### [DELETE] `/clients/{client_id}`
*   **Mô tả**: Xóa mềm khách hàng (Đặt ngày xóa vào `deleted_at`).
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `client:delete` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `client_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ClientResponse]`)**: Trả về thông tin của khách hàng bị xóa mềm.

---

### 3.6 Nhóm Tìm kiếm & AI Search (`/search`)

Các cổng API phục vụ tìm kiếm thông minh kết hợp giữa NLP (Natural Language Processing) và bộ lọc thuộc tính bất động sản truyền thống.

#### [POST] `/search`
*   **Mô tả**: Endpoint chính thực hiện tìm kiếm BDS. Hệ thống tiếp nhận yêu cầu dạng văn bản tự nhiên (`query_text`) cùng bộ lọc nâng cao từ FE, phân tích ý đồ tìm kiếm (Intent parsing) trên backend và trả về các tin đăng phù hợp kèm theo thông tin các bộ lọc đã được backend tự động áp dụng.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `search:read`.
*   **Request Body (`SearchRequest`)**:
    *   `query_text` (String, Mặc định: `""`, Tối đa 2000 ký tự): Câu tìm kiếm tự do (ví dụ: "cần mua căn hộ 2pn giá dưới 3 tỷ ở Bình Thạnh").
    *   `client_id` (Integer, Tùy chọn): Gắn ID khách hàng để hệ thống tự động tải sở thích/ngân sách khách hàng làm ngữ cảnh gợi ý.
    *   `session_id` (Integer, Tùy chọn): Gắn phiên chat hiện tại để liên đới kết quả.
    *   `intent` (String, Tùy chọn, Tối đa 100 ký tự)
    *   *Bộ lọc thuộc tính kế thừa từ `SearchFilters`* (Tất cả là Tùy chọn): `status`, `listing_type`, `property_type`, `min_price`, `max_price`, `min_area`, `max_area`, `location_json`, `tag`, `min_front`, `max_front`, `min_room`, `max_room`, `min_toilet`, `max_toilet`, `min_floor`, `max_floor`, `limit` (Mặc định 20), `offset` (Mặc định 0), `sort_by` (`created_at`, `updated_at`, `price`, `area`), `sort_order` (`asc`, `desc`).
*   **Response (`BaseResponse[SearchResult]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "items": [
          {
            "id": 10,
            "tenant_id": 1,
            "title": "Căn hộ Vinhomes 2PN tầng cao",
            "price": 2850000000.0,
            "area": 65.0,
            "listing_type": "sell",
            "property_type": "apartment",
            "status": "active",
            "address_text": "Bình Thạnh, TP.HCM",
            "created_at": "2026-05-21T09:00:00Z",
            "updated_at": "2026-05-21T09:00:00Z",
            "deleted_at": null
          }
        ],
        "total": 1,
        "limit": 20,
        "offset": 0,
        "query_text": "cần mua căn hộ 2pn giá dưới 3 tỷ ở Bình Thạnh",
        "search_query_id": 102,
        "applied_filters": {
          "listing_type": "sell",
          "property_type": "apartment",
          "max_price": 3000000000.0,
          "min_room": 2
        }
      }
    }
    ```

#### [POST] `/search/feedback`
*   **Mô tả**: Lưu lại hành động phản hồi của người dùng đối với các kết quả tìm kiếm bất động sản (ví dụ: click mở xem, bấm lưu, ẩn tin, hoặc đánh dấu không liên quan). Đây là cơ sở dữ liệu huấn luyện để cải thiện thuật toán gợi ý AI.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `search:create`.
*   **Request Body (`SearchFeedbackRequest`)**:
    *   `search_query_id` (Integer, Bắt buộc, `>= 1`): ID của lượt tìm kiếm được trả về từ `/search`.
    *   `listing_id` (Integer, Tùy chọn, `>= 1`): ID của tin đăng tương tác.
    *   `feedback_type` (String, Bắt buộc): `click`, `save`, `dismiss`, hoặc `not_relevant`.
*   **Response (`BaseResponse[SearchFeedbackResult]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "saved": 1
      }
    }
    ```

---

### 3.7 Nhóm AI Copilot Chat & Memory (`/chat`)

Tâm điểm AI của dự án, quản lý hội thoại thời gian thực tích hợp điều phối LangGraph + Gemini, kết hợp tự động trích xuất thông tin khách hàng đẩy vào bộ nhớ dài hạn (Mem0 + Qdrant Vector).

#### [GET] `/chat/sessions`
*   **Mô tả**: Lấy danh sách toàn bộ các phiên hội thoại AI của Broker hiện tại trong Tenant.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:read`.
*   **Query Parameters**:
    *   `limit` (Integer, Mặc định: 20)
    *   `offset` (Integer, Mặc định: 0)
*   **Response (`BaseResponse[ChatSessionListResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "items": [
          {
            "id": 5,
            "tenant_id": 1,
            "broker_user_id": 1,
            "client_id": 1,
            "title": "Tư vấn nhu cầu anh Nguyễn Khách Hàng",
            "status": "active",
            "summary_text": "Khách hàng muốn tìm mua nhà tại quận Bình Thạnh tài chính 6 tỷ...",
            "context_json": {
              "initial_trigger": "user_ui"
            },
            "created_at": "2026-05-21T10:00:00Z",
            "updated_at": "2026-05-21T10:10:00Z"
          }
        ],
        "total": 1,
        "limit": 20,
        "offset": 0
      }
    }
    ```

#### [POST] `/chat/sessions`
*   **Mô tả**: Khởi tạo một phiên hội thoại mới với AI. Có thể liên kết trước với một khách hàng (`client_id`) để AI tự động nạp hồ sơ của khách hàng đó vào trí nhớ hội thoại.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:create`.
*   **Request Body (`ChatSessionCreate`)**:
    *   `title` (String, Tùy chọn, Tối đa 255 ký tự): Tiêu đề phiên chat (nếu trống, hệ thống sẽ tự sinh dựa trên câu chat đầu tiên).
    *   `client_id` (Integer, Tùy chọn): ID khách hàng liên kết.
    *   `context_json` (Object, Tùy chọn): Cấu hình bổ sung.
*   **Response (`BaseResponse[ChatSessionResponse]`)**: Dữ liệu chi tiết phiên chat vừa tạo.

#### [GET] `/chat/sessions/{session_id}`
*   **Mô tả**: Lấy thông tin cấu hình chi tiết của một phiên chat cụ thể.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:read` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `session_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ChatSessionResponse]`)**: Chi tiết cấu hình phiên chat.

#### [PATCH] `/chat/sessions/{session_id}`
*   **Mô tả**: Thay đổi tiêu đề phiên chat hoặc đổi khách hàng đang liên kết.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `session_id` (Integer, Bắt buộc)
*   **Request Body (`ChatSessionUpdate`)**:
    *   `title` (String, Tùy chọn, Tối đa 255 ký tự)
    *   `client_id` (Integer, Tùy chọn)
*   **Response (`BaseResponse[ChatSessionResponse]`)**: Trạng thái phiên chat sau sửa đổi.

#### [DELETE] `/chat/sessions/{session_id}`
*   **Mô tả**: Xóa phiên chat và toàn bộ các tin nhắn bên trong (Xóa mềm).
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:delete` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `session_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[bool]`)**: Trả về `{"data": true}` khi thành công.

#### [GET] `/chat/sessions/{session_id}/messages`
*   **Mô tả**: Tải lịch sử tin nhắn trong phiên chat phục vụ dựng khung chat phía FE.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:read` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `session_id` (Integer, Bắt buộc)
*   **Query Parameters**:
    *   `limit` (Integer, Mặc định: 20): Số tin nhắn tải về.
*   **Response (`BaseResponse[ChatMessageListResponse]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "items": [
          {
            "id": 12,
            "session_id": 5,
            "sender_type": "user",
            "sender_user_id": 1,
            "message_type": "text",
            "content": "Khách thích căn nhà phố nào ở Bình Thạnh không em?",
            "meta_data": {},
            "created_at": "2026-05-21T10:05:00Z"
          },
          {
            "id": 13,
            "session_id": 5,
            "sender_type": "assistant",
            "sender_user_id": null,
            "message_type": "text",
            "content": "Dựa trên bộ nhớ, anh Nguyễn Khách Hàng thích căn nhà 3 phòng ngủ...",
            "meta_data": {
              "model_name": "gemini-1.5-pro",
              "latency_ms": 1120
            },
            "created_at": "2026-05-21T10:05:02Z"
          }
        ],
        "total": 2
      }
    }
    ```

#### [POST] `/chat/messages/ai`
*   **Mô tả**: **Cổng gọi hội thoại với AI (Orchestrator).** Nhận tin nhắn từ Broker, kích hoạt luồng LangGraph tích hợp dịch vụ gọi Gemini. Hệ thống sẽ tự động tổng hợp thông tin dự án, chạy vector search tìm kiếm BDS, tra cứu bộ nhớ dài hạn, sinh câu trả lời đồng thời kích hoạt một tiến trình ngầm (Background Thread) phân tích văn bản để tự động trích xuất sở thích khách hàng đẩy ngược vào bộ nhớ dài hạn và cập nhật tóm tắt ngắn hạn.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:create` (Kiểm tra quyền sở hữu trên Session).
*   **Request Body (`ChatMessageCreate`)**:
    *   `session_id` (Integer, Bắt buộc, `>= 1`)
    *   `content` (String, Bắt buộc, Độ dài: 1 - 12000 ký tự): Câu hỏi/yêu cầu gửi đến AI Copilot.
    *   `message_type` (String, Mặc định: `"text"`): Loại tin nhắn.
    *   `meta_data` (Object, Tùy chọn): Thuộc tính tùy chọn gửi lên.
*   **Response (`BaseResponse[ChatMessageResponse]`)**: Câu trả lời chính thức từ AI Assistant.
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": {
        "id": 14,
        "session_id": 5,
        "sender_type": "assistant",
        "sender_user_id": null,
        "message_type": "text",
        "content": "Dạ, em đã tìm thấy 2 căn nhà phố phù hợp tại Bình Thạnh có giá dưới 7 tỷ...",
        "meta_data": {
          "model_name": "gemini-1.5-pro",
          "latency_ms": 1380,
          "search_query_id": 105
        },
        "created_at": "2026-05-21T10:10:02Z"
      }
    }
    ```

#### [GET] `/chat/sessions/{session_id}/memories`
*   **Mô tả**: Tải danh sách bộ nhớ dài hạn (Các sự thật - **Facts** về khách hàng) mà AI tự động trích xuất từ cuộc trò chuyện hiện tại hoặc các cuộc trò chuyện trước đó của khách hàng này từ Qdrant/Mem0.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:read` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `session_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[list[dict]]`)**:
    ```json
    {
      "success": true,
      "status_code": 200,
      "message": "Success",
      "data": [
        {
          "id": "mem_fac_11abc",
          "text": "Khách hàng muốn có sân đỗ ô tô",
          "created_at": "2026-05-21T10:05:30Z"
        },
        {
          "id": "mem_fac_22def",
          "text": "Khách không thích nhà hướng Tây",
          "created_at": "2026-05-21T10:05:35Z"
        }
      ]
    }
    ```

#### [DELETE] `/chat/memories/{memory_id}`
*   **Mô tả**: Xóa bỏ một thông tin bộ nhớ dài hạn (Fact) của khách hàng bị AI trích xuất sai hoặc không còn phù hợp.
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:delete`.
*   **Path Parameters**:
    *   `memory_id` (String, Bắt buộc): Mã bộ nhớ được lấy từ API danh sách memories.
*   **Response (`BaseResponse[bool]`)**: Trả về `{"data": true}` khi xóa thành công.

#### [POST] `/chat/sessions/{session_id}/reset-memory`
*   **Mô tả**: Khôi phục lại trạng thái bộ nhớ ngắn hạn của phiên chat (Hủy thông tin summary hiện tại và reset biến đếm lượt hội thoại).
*   **Quyền truy cập**: **Authenticated User** + Quyền hạn `chat:update` (Kiểm tra quyền sở hữu).
*   **Path Parameters**:
    *   `session_id` (Integer, Bắt buộc)
*   **Response (`BaseResponse[ChatSessionResponse]`)**: Dữ liệu phiên chat sau khi reset bộ nhớ ngắn hạn.

---

## 4. Backlog - Các Endpoint CHƯA PHÁT TRIỂN trong thực tế

Để tránh hiểu nhầm cho đội ngũ phát triển Frontend, dưới đây là danh sách các API được liệt kê trong tài liệu thiết kế cũ nhưng **hiện chưa được phát triển hoặc chưa có route thật trên Backend**:

### 4.1 Quản trị Người dùng (User CRUD)
*Các chức năng này hiện tại được cấu hình gộp qua router auth hoặc quản lý cứng, chưa có API CRUD riêng biệt:*
*   `POST /users` (Tạo mới User thủ công từ Admin)
*   `GET /users` & `GET /users/{id}` (Xem danh sách/chi tiết user)
*   `PATCH /users/{id}` & `PATCH /users/{id}/status` & `PATCH /users/{id}/role` (Cập nhật thông tin/trạng thái/vai trò)
*   `DELETE /users/{id}` (Xóa user)

### 4.2 Quản trị Phiên làm việc (Session Management)
*   `GET /users/me/sessions` (Xem danh sách các phiên đăng nhập đang hoạt động)
*   `DELETE /users/me/sessions/{sessionId}` (Thu hồi một phiên đăng nhập)
*   `DELETE /users/me/sessions` (Hủy toàn bộ phiên đăng nhập)

### 4.3 CRUD Quyền hạn nâng cao (Permissions & Custom Roles)
*Hệ thống hiện dùng phân quyền tĩnh được seeding sẵn trong Database, chưa hỗ trợ CRUD động từ client:*
*   `GET /permissions`, `POST /permissions`, `GET /permissions/{id}`, `PATCH /permissions/{id}`, `DELETE /permissions/{id}`
*   `POST /roles`, `PATCH /roles/{id}`, `DELETE /roles/{id}`
*   `GET /roles/{id}/users`, `POST /roles/{id}/users`, `DELETE /roles/{id}/users/{userId}`
*   `GET /roles/{id}/permissions`, `POST /roles/{id}/permissions`, `DELETE /roles/{id}/permissions/{permissionId}`

### 4.4 Thao tác tin đăng BDS nâng cao (Listing Media/Analytics)
*   `POST /listings/{id}/media`, `GET /listings/{id}/media`, `DELETE /listings/{id}/media/{mediaId}` (Thao tác file media đơn lẻ)
*   `PATCH /listings/{id}/tags`, `PATCH /listings/{id}/attributes`, `PATCH /listings/{id}/geo` (Cập nhật trường phân mảnh riêng lẻ)
*   `GET /listings/{id}/stats`, `GET /listings/popular`, `GET /listings/trending` (API Thống kê tin đăng)

### 4.5 Thao tác khách hàng nâng cao (Client Notes/Preferences CRUD)
*   `GET /clients/{id}/summary` (Tổng kết khách hàng riêng biệt)
*   `GET /clients/{id}/notes`, `POST /clients/{id}/notes`, `PATCH /clients/{id}/notes/{noteId}`, `DELETE /clients/{id}/notes/{noteId}` (Ghi chú thô của khách hàng)
*   `GET /clients/{id}/preferences`, `PATCH /clients/{id}/preferences`, `POST /clients/{id}/preferences/tags`, `DELETE /clients/{id}/preferences/tags/{tag}` (Cấu hình bộ lọc thô)

### 4.6 Thống kê và Báo cáo hoạt động (Dashboard/Audit Logs)
*   `GET /dashboard`, `GET /dashboard/summary`, `GET /dashboard/activity`
*   `GET /stats/daily`, `GET /stats/daily/{date}`, `GET /stats/metrics`
*   `GET /activity-logs`, `GET /activity-logs/{id}`, `POST /activity-logs`
*   `POST /events`, `POST /events/batch`

### 4.7 Đồng bộ hóa & Sync Jobs (Elasticsearch/Search index Sync)
*   `POST /sync/listings`, `POST /sync/listings/{id}`, `POST /sync/reindex`
*   `GET /sync/jobs`, `GET /sync/jobs/{id}`
*   `GET /jobs`, `GET /jobs/{id}`, `PATCH /jobs/{id}/retry`, `PATCH /jobs/{id}/cancel`

### 4.8 Upload File chung & Media Gallery
*   `POST /files/upload`, `POST /files/batch-upload`, `GET /files/{id}`, `DELETE /files/{id}`
*   `GET /media`, `GET /media/{id}`

---

## 5. Lưu ý đặc biệt dành cho Frontend khi gọi API

1.  **JWT Token**: Đừng quên gắn Header `Authorization: Bearer <access_token>` cho tất cả các API ngoại trừ nhóm `/auth` (đăng ký, login, refresh, logout, quên mật khẩu) và `/health`.
2.  **Cookie**: API Login và Refresh tự động thiết lập Cookie `refresh_token`. Hãy đảm bảo cấu hình HTTP client ở FE có bật tính năng gửi cookie trong request (đối với Axios, hãy cấu hình `{ withCredentials: true }`).
3.  **Tenant Context**: Đảm bảo tài khoản người dùng của bạn đã được gắn `tenant_id` hợp lệ trong cơ sở dữ liệu. Nếu không, các endpoint thuộc Listing, Client, Search và Chat sẽ báo lỗi không xác định được phạm vi Tenant (Tenant Mismatch).
4.  **Bọc BaseResponse**: Mọi đối tượng dữ liệu trả về đều nằm bên dưới lớp bọc `.data`. FE cần truy cập vào `.data` trước khi đọc thông tin chi tiết (ví dụ: `response.data.items`).
5.  **Cập nhật dữ liệu**: Đối với phương thức `PATCH` (như `/listings/{id}`, `/clients/{id}`), chỉ truyền lên các thuộc tính có thay đổi, giữ nguyên các thuộc tính khác.
