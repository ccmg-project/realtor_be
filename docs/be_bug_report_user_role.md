# Báo cáo xử lý lỗi (Bug Report): Missing `role_code` in User API responses

## 1. Mô tả lỗi
- **Triệu chứng:** Frontend hiển thị 100% User là "Môi giới" (Broker).
- **Nguyên nhân gốc rễ:**
  - Database Postgres lưu đúng `role_id` cho từng User (1: SUPER_ADMIN, 2: TENANT_ADMIN, 3: BROKER).
  - API `GET /api/v1/users/` (trả về danh sách) định nghĩa schema `UserPublic` có thuộc tính `role_code`, nhưng model Database `User` (SQLAlchemy) lại không có trường này.
  - Khi Pydantic ép kiểu `UserPublic.model_validate(u, from_attributes=True)`, nó không tìm thấy `role_code` trong object User, dẫn đến bị `None`.
  - Frontend nhận API không có trường `role_code` nên rơi vào fallback mặc định `user.role_code || "BROKER"`.

## 2. Cách khắc phục đã thực hiện ở Backend
**File 1: `app/models/user.py`**
- Thêm `@property` `role_code` vào model `User` để Pydantic tự động map giá trị.
```python
@property
def role_code(self) -> str | None:
    return self.role.code if self.role else None
```

**File 2: `app/repositories/user_repository.py`**
- Sửa hàm `list_users_by_tenant` để eager-load bảng `roles` (bằng `joinedload`) để ngăn lỗi N+1 Query và đắp đầy đủ dữ liệu cho relationship `role`.

## 3. Kết quả
API `GET /api/v1/users/` đã trả ra trường `role_code` đúng với Database, giải quyết triệt để lỗi Frontend hiển thị sai vai trò của người dùng.
