# Báo cáo Lỗi Backend (Backend Bug Report)

**Ngày báo cáo:** 26/05/2026
**Tính năng ảnh hưởng:** Cập nhật & Xóa người dùng (Update & Delete User)

## 1. Mô tả lỗi
- **Triệu chứng:** Khi Frontend gọi API `PATCH /api/v1/users/{id}` hoặc API liên quan đến xóa người dùng, Server trả về lỗi `500 Internal Server Error`.
- **Traceback / Error Log:** 
  `AttributeError: 'UserDatabaseService' object has no attribute 'update'`
  `AttributeError: 'UserDatabaseService' object has no attribute 'soft_delete'`
- **Vị trí phát sinh:** `app/repositories/user_repository.py` dòng 78 và 81.

## 2. Nguyên nhân (Root Cause)
Lớp `UserDatabaseService` kế thừa từ `DatabaseService` và gọi hàm `self.update()` cũng như `self.soft_delete()` từ lớp cha. Tuy nhiên, lớp cha `DatabaseService` (tại `app/database/service.py`) lại **chưa được khai báo (implement)** 2 hàm này.

## 3. Mã nguồn đã được thêm để sửa lỗi (Giải pháp)
Các hàm sau đã được bổ sung trực tiếp vào `app/database/service.py` (lớp `DatabaseService`):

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

**Đề xuất cho team BE:**
Vui lòng review lại đoạn code trên và merge vào nhánh chính để Frontend có thể hoạt động ổn định chức năng quản lý người dùng.
