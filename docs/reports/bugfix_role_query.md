# Báo cáo sửa lỗi API danh sách Phân quyền (Role)

## 1. Mô tả lỗi
- **Hiện tượng (Frontend)**: Khi người dùng đăng nhập bằng tài khoản **Super Admin** và truy cập vào trang Ma trận Phân quyền, bảng chỉ hiển thị duy nhất 1 cột là `Super Admin` (hoặc hiển thị lặp lại nếu có lỗi render). Các Role khác như `Tenant Admin`, `Broker` bị biến mất hoàn toàn.
- **Tác động**: Super Admin không thể xem hoặc quản lý được các Role khác thuộc các Tenant cấp dưới, dẫn đến mất khả năng quản trị hệ thống.

## 2. Nguyên nhân gốc rễ (Root Cause)
Lỗi xuất phát từ logic query Database trong file `app/api/routers/role.py` tại endpoint `GET /roles`:

```python
stmt = select(Role).where(Role.tenant_id == current_user.tenant_id)
```

- Tài khoản **Super Admin** được thiết kế là tài khoản cấp hệ thống, do đó `tenant_id` của tài khoản này là `None`.
- Khi câu query trên thực thi với Super Admin, SQLAlchemy tự động biên dịch điều kiện `Role.tenant_id == None` thành câu lệnh SQL `WHERE tenant_id IS NULL`.
- Trong cơ sở dữ liệu, Role duy nhất có `tenant_id` bằng `NULL` đáng lẽ phải là `SUPER_ADMIN`. Nhưng do lỗi số 2 bên dưới, có tới 3 dòng `SUPER_ADMIN` trong DB. Hậu quả là API trả về mảng chứa 3 phần tử `SUPER_ADMIN`.

### Lỗi 2: Trùng lặp dữ liệu Super Admin (Database & Seed)
- **Cơ chế SQL `UniqueConstraint`**: Trong bảng `roles`, có đặt ràng buộc duy nhất trên cặp `(tenant_id, code)`. Tuy nhiên, theo chuẩn SQL, `NULL != NULL`. Do đó, cơ sở dữ liệu vẫn cho phép lưu nhiều dòng có cùng `(NULL, 'SUPER_ADMIN')`.
- **Logic Seed Data**: Trong `app/seeds/initial.py`, khi kiểm tra Role cũ để tránh tạo trùng, hệ thống dùng lệnh `Role.tenant_id.in_([None, tenant_id])`. Khổ nỗi, lệnh `IN (NULL)` trong SQL luôn trả về `FALSE`. Kết quả là script không bao giờ nhận diện được Super Admin cũ, và tự động tạo mới thêm một dòng Super Admin nữa mỗi lần chạy! (Script chạy 3 lần sinh ra 3 dòng).

## 3. Cách khắc phục (Resolution)

**Bước 1: Cập nhật API GET /roles (Backend)**
Đã cập nhật lại logic của endpoint `GET /roles` trong file `app/api/routers/role.py`:

```python
stmt = select(Role)
if current_user.tenant_id is not None:
    stmt = stmt.where(Role.tenant_id == current_user.tenant_id)
```
- Nếu là Super Admin (`tenant_id` là None), truy vấn lấy ra **toàn bộ** danh sách các Role.

**Bước 2: Sửa lỗi Seed Data `initial.py`**
Đã thay đổi câu lệnh query check tồn tại Role:
- **Cũ**: `Role.tenant_id.in_([None, tenant_id])`
- **Mới**: `or_(Role.tenant_id.is_(None), Role.tenant_id == tenant_id)`
Điều này đảm bảo hàm Seed có thể bắt chính xác giá trị `NULL` trong SQL và không đẻ thêm Super Admin mới.

**Bước 3: Dọn dẹp Database (Clean up)**
Đã chạy một script trực tiếp xóa đi 2 dòng `SUPER_ADMIN` thừa (chỉ giữ lại bản ghi đang được mapping với tài khoản admin hiện tại), trả Database về trạng thái trong sạch nguyên bản.

## 4. Trạng thái
- Lỗi đã được khắc phục hoàn toàn ở cả 3 mặt: Logic API, Bug sinh dữ liệu trùng lặp, và Dọn dẹp rác DB.
- Đã test lại thành công: Giao diện Frontend hiển thị chính xác và duy nhất 3 cột chuẩn (`Super Admin`, `Tenant Admin`, `Broker`).
