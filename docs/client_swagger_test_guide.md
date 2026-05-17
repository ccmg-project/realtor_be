# Hướng dẫn test Swagger cho `client` endpoints

Tài liệu này dùng để test nhanh các endpoint trong `app/api/routers/client.py` bằng Swagger UI.

## Account seed để test

Sau khi chạy seed ở `app/seeds/initial.py`, sẽ có 3 account chính:

### 1. `admin@realtor.ai`
- Role: `SUPER_ADMIN`
- Mật khẩu: `sample-password`
- Dùng để test:
  - bỏ qua tenant context nếu hệ thống cho phép
  - kiểm tra quyền cao nhất
  - xem được dữ liệu rộng hơn tenant thường

### 2. `tenantadmin@realtor.ai`
- Role: `TENANT_ADMIN`
- Mật khẩu: `sample-password`
- Dùng để test:
  - CRUD client đầy đủ trong tenant
  - test permission `client.create`, `client.read`, `client.update`, `client.delete`
  - test tenant isolation ở mức admin tenant

### 3. `broker@realtor.ai`
- Role: `BROKER`
- Mật khẩu: `sample-password`
- Dùng để test:
  - client do chính mình tạo
  - test ownership rule
  - test quyền hạn chế hơn tenant admin

## Data seed sẵn để test

Seed cũng tạo sẵn dữ liệu mẫu để test nhanh:

- Tenant: `realtor-demo`
- Listing mẫu: `Seed Listing A`
- Client mẫu: `Seed Client A`
- Chat mẫu: `Seed Chat A`
- Search query mẫu: `apartments district 1`

## Chuẩn bị dữ liệu

- Chạy `db init` bằng seed trong `app/seeds/initial.py`
- Đảm bảo database đã có:
  - tenant
  - role
  - permission
  - user seed ở trên
  - client/listing mẫu nếu muốn test list/detail/update/delete

## Mở Swagger

- Chạy backend như bình thường
- Mở Swagger UI tại:
  - `/docs`

## Cách test chung

1. Chọn endpoint
2. Bấm `Try it out`
3. Nhập `client_id`, payload hoặc query params
4. Bấm `Execute`
5. Kiểm tra:
   - status code
   - `success`
   - `message`
   - `data`

## Các endpoint cần test

### 1. `GET /api/v1/clients`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu:
- `TENANT_ADMIN` thấy toàn bộ client trong tenant
- `BROKER` chỉ thấy client của chính mình

Test case:
- không truyền gì → trả danh sách mặc định
- truyền `limit`, `offset`
- truyền `status`
- truyền `keyword`
- truyền `phone`
- truyền `email`
- truyền `sort_by=created_at|updated_at|full_name`
- truyền `sort_order=asc|desc`

Kỳ vọng:
- `200 OK`
- response có `items`, `total`, `limit`, `offset`

### 2. `POST /api/v1/clients`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: tạo client mới.

Payload mẫu:
- `full_name`
- `phone`
- `email`
- `customer_type`
- `goal_type`
- `budget_min`
- `budget_max`
- `status`
- `summary`
- `preference_json`
- `interaction_json`

Test case:
- tạo mới với dữ liệu hợp lệ
- thử `status` không hợp lệ
- thử `budget_min > budget_max`
- thử email sai định dạng

Kỳ vọng:
- dữ liệu hợp lệ → `200 OK`
- dữ liệu sai → `422 Unprocessable Entity`

### 3. `GET /api/v1/clients/{client_id}`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: xem chi tiết client.

Test case:
- nhập `client_id` tồn tại
- nhập `client_id` không tồn tại

Kỳ vọng:
- tồn tại → `200 OK`
- không tồn tại → `404 Not Found`

### 4. `PATCH /api/v1/clients/{client_id}`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: cập nhật client.

Payload có thể gồm:
- `full_name`
- `phone`
- `email`
- `customer_type`
- `goal_type`
- `budget_min`
- `budget_max`
- `status`
- `summary`
- `preference_json`
- `interaction_json`

Test case:
- update một field đơn lẻ
- update nhiều field cùng lúc
- update `status` qua endpoint này
- thử status không hợp lệ
- thử budget không hợp lệ
- update client không thuộc user hiện tại

Kỳ vọng:
- hợp lệ → `200 OK`
- sai validation → `422 Unprocessable Entity`
- không có quyền / sai ownership → `403 Forbidden`

### 5. `DELETE /api/v1/clients/{client_id}`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`

Mục tiêu: soft delete client.

Test case:
- delete client thuộc quyền
- delete client của user khác

Kỳ vọng:
- hợp lệ → `200 OK`
- không có quyền → `403 Forbidden`
- sau delete, client không còn ở list active

### 6. `GET /api/v1/clients/{client_id}/listings`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: xem danh sách listing đã gửi cho client.

Test case:
- client có listing đã gửi
- client chưa có listing nào

Kỳ vọng:
- `200 OK`
- response là list items

### 7. `GET /api/v1/clients/{client_id}/listings/{listing_id}`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: kiểm tra listing đã gửi hay chưa.

Test case:
- cặp client/listing đã tồn tại trong bảng liên kết
- cặp client/listing chưa từng gửi

Kỳ vọng:
- `200 OK`
- response có `already_sent: true|false`

### 8. `POST /api/v1/clients/{client_id}/listings/{listing_id}`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: gắn một listing vào client khi broker gửi/chia sẻ listing đó.

Query param tùy chọn:
- `message` để lưu lời nhắn kèm listing

Test case:
- link listing hợp lệ cho client thuộc cùng tenant
- thử link lại cùng cặp client/listing đã tồn tại
- thử link listing không thuộc tenant hiện tại
- thử link client không thuộc quyền sở hữu của broker

Kỳ vọng:
- tạo mới → `200 OK`
- đã tồn tại → vẫn trả `200 OK` và báo đã link sẵn
- sai tenant / sai ownership → `403 Forbidden` hoặc `404 Not Found` theo policy hiện có

### 9. `DELETE /api/v1/clients/{client_id}/listings/{listing_id}`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: bỏ liên kết listing khỏi client.

Test case:
- unlink relation đã tồn tại
- thử unlink relation chưa tồn tại
- thử unlink client không thuộc quyền sở hữu của broker

Kỳ vọng:
- hợp lệ → `200 OK`
- không tìm thấy relation → `404 Not Found`
- sai ownership / tenant → `403 Forbidden` hoặc `404 Not Found` theo policy hiện có

### 10. `GET /api/v1/clients/{client_id}/context`

Dùng tốt nhất với:
- `tenantadmin@realtor.ai`
- `broker@realtor.ai`

Mục tiêu: lấy context chuẩn cho search/chat từ client.

Dữ liệu kỳ vọng trong response:
- `summary`
- `preference_json`
- `interaction_json`
- `recent_listings`

Test case:
- client có summary và preference
- client có interaction history
- client có listing đã gửi gần đây

Kỳ vọng:
- `200 OK`
- response trả đủ context để dùng lại cho search/chat

## Các case RBAC / tenant nên test

### Với `tenantadmin@realtor.ai`

- gọi được toàn bộ CRUD client trong tenant
- test xem/sửa/xóa `Seed Client A` và `Seed Client B`
- list client phải thấy cả 2 seed client

### Với `broker@realtor.ai`

- tạo client mới
- xem client do mình tạo
- sửa client do mình tạo
- xóa client do mình tạo
- list client chỉ thấy client do chính mình tạo
- nếu seed client không phải của broker này thì không nên thấy trong list

### Với `admin@realtor.ai`

- test quyền cao nhất
- kiểm tra hệ thống có cho bỏ qua tenant context hay không
- nếu endpoint nào vẫn yêu cầu tenant, kiểm tra response 403

## Lỗi thường gặp cần kiểm tra

- `403` khi thiếu permission
- `403` khi thiếu tenant context
- `404` khi client không tồn tại
- `422` khi payload sai validation
- response lỗi phải có format thống nhất:
  - `success: false`
  - `status_code`
  - `message`
  - `details` nếu là validation error

## Checklist nhanh

- [ ] Đăng nhập bằng `tenantadmin@realtor.ai`
- [ ] Đăng nhập bằng `broker@realtor.ai`
- [ ] Đăng nhập bằng `admin@realtor.ai`
- [ ] List client
- [ ] Create client
- [ ] Get detail client
- [ ] Update client
- [ ] Update status trong `PATCH /api/v1/clients/{client_id}`
- [ ] Delete client
- [ ] List sent listings
- [ ] Check already sent listing
- [ ] Test RBAC theo role
- [ ] Test tenant isolation
- [ ] Test ownership rule
