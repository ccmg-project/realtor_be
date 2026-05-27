# Báo cáo xử lý lỗi (Bug Report): Client Interaction Logging Silently Failing

## 1. Mô tả lỗi
- **Thành phần ảnh hưởng:** Tính năng ghi log tương tác khách hàng (Client CRM - Interaction Logging).
- **Triệu chứng:** Khi người dùng thêm một tương tác mới (vd: ghi chú, gọi điện) cho khách hàng, hệ thống xử lý không báo lỗi nhưng dữ liệu tương tác không được lưu xuống Database một cách âm thầm (silently failing).
- **Nguyên nhân gốc rễ:**
  - Trong SQLAlchemy, khi cập nhật trực tiếp một trường có kiểu JSON (JSONB) bằng cách thay đổi object bên trong nó (in-place update đối với `client.interaction_json`), cơ chế theo dõi thay đổi (dirty tracking) của SQLAlchemy sẽ không nhận diện được đó là một sự thay đổi.
  - Do SQLAlchemy không biết trường JSON đã bị thay đổi, khi gọi lệnh `commit()` hoặc `flush()`, nó sẽ bỏ qua và không phát sinh câu lệnh `UPDATE` xuống database.

## 2. Cách khắc phục đã thực hiện ở Backend
**File:** `app/repositories/client_repository.py`
- **Giải pháp:** Sử dụng hàm `flag_modified` từ `sqlalchemy.orm.attributes` để ép buộc SQLAlchemy đánh dấu trường `interaction_json` là đã bị thay đổi (dirty).
- **Chi tiết Code:**
```python
from sqlalchemy.orm.attributes import flag_modified

def append_interaction(self, client: Client, event: dict) -> Client:
    # ... logic cập nhật interaction_json ...
    client.interaction_json = interaction_json
    
    # Bổ sung lệnh này để đánh dấu JSON column đã thay đổi
    flag_modified(client, "interaction_json")
    
    self.flush()
    return client
```

## 3. Kết quả
Dữ liệu interaction event của khách hàng (note, email, call...) đã được persist (lưu) xuống Database Postgres thành công mỗi khi có phát sinh thay đổi. Lỗi silent fail đã được giải quyết triệt để.
