# Kiến trúc Dữ liệu Thông số Bất động sản (Attribute Architecture)

Tài liệu này quy định cách xử lý các thông số phụ (Attributes) của một bất động sản để cân bằng giữa sự linh hoạt (cho phép nhập tuỳ ý) và sự chuẩn hoá (để Frontend dễ dàng hiển thị Icon).

---

## ⚠️ Key mismatch giữa BE và FE — BE là chuẩn

Qua kiểm tra thực tế, BE (`listing.py`) và FE (`constants/listing.ts`) đang dùng **tên key khác nhau** cho cùng một thông số. **Lấy key của BE làm chuẩn** vì data trong DB đã theo BE. FE cần cập nhật `ATTRIBUTE_CONFIG` để khớp.

| Ý nghĩa | **Key chuẩn (BE/DB)** | **Key FE hiện tại** | Hành động FE cần làm |
|---|---|---|---|
| Số phòng ngủ | `room` | `bedrooms` | ❌ Đổi thành `room` |
| Số phòng tắm | `toilet` | `bathrooms` | ❌ Đổi thành `toilet` |
| Số tầng | `floor` | `floors` | ❌ Đổi thành `floor` |
| Mặt tiền (m) | `front` | `frontage` | ❌ Đổi thành `front` |
| Đường vào (m) | `road_width` | `alley_width` | ❌ Đổi thành `road_width` |
| Hướng nhà | `direction` | `direction` | ✅ Đã khớp |
| Hướng ban công | `balcony_direction` | `balcony_direction` | ✅ Đã khớp |
| Pháp lý | `legal_status` | `legal` | ❌ Đổi thành `legal_status` |
| Nội thất | `furniture` | `furniture` | ✅ Đã khớp |

---

## 1. Cơ sở dữ liệu (Database Schema)

Các thông số được lưu dưới dạng JSON trong cột `attributes` của bảng `Listing`. Không cần tạo thêm cột mới cho các thông số phát sinh.

Cấu trúc JSON quy chuẩn chia làm 2 phần:

### Core Keys (Thông số chuẩn)

Các key được định nghĩa trước bằng tiếng Anh, FE dùng `ATTRIBUTE_CONFIG` để map Icon tương ứng.

| Key (DB/BE chuẩn) | Kiểu dữ liệu | Ý nghĩa | Enum values (nếu có) |
|---|---|---|---|
| `room` | `number` | Số phòng ngủ | — |
| `toilet` | `number` | Số phòng tắm / vệ sinh | — |
| `floor` | `number` | Số tầng | — |
| `front` | `number` | Mặt tiền (m) | — |
| `road_width` | `number` | Độ rộng đường vào (m) | — |
| `direction` | `string` (Enum) | Hướng nhà | `"Đông"`, `"Tây"`, `"Nam"`, `"Bắc"`, `"Đông Bắc"`, `"Đông Nam"`, `"Tây Bắc"`, `"Tây Nam"` |
| `balcony_direction` | `string` (Enum) | Hướng ban công | *(Cùng giá trị với `direction`)* |
| `legal_status` | `string` (Enum) | Tình trạng pháp lý | `"Sổ đỏ/Sổ hồng"`, `"Hợp đồng mua bán"`, `"Giấy tay"`, `"Đang chờ sổ"` |
| `furniture` | `string` (Enum) | Tình trạng nội thất | `"Cơ bản"`, `"Đầy đủ"`, `"Bàn giao thô"`, `"Nhà trống"` |

### Extra Features (Thông số ngoại lai)

Mảng chứa các thông số dị biệt do người dùng tự nhập mà hệ thống chưa nhận dạng được.
Key: `extra_features`, kiểu `string[]`.

**Ví dụ một JSON chuẩn:**
```json
{
  "bedrooms": 3,
  "bathrooms": 2,
  "floors": 3,
  "frontage": 5,
  "alley_width": 10,
  "direction": "Đông Nam",
  "balcony_direction": "Tây Bắc",
  "legal": "Sổ đỏ/Sổ hồng",
  "furniture": "Đầy đủ",
  "extra_features": [
    "Hầm rượu: Có",
    "Bảo vệ 24/7"
  ]
}
```

---

## 2. Luồng xử lý (Data Flow)

### Flow 1: Nhập tay trên Giao diện Web (Frontend)
1. Cung cấp một section "Thông số chuẩn" với Dropdown chọn key từ `ATTRIBUTE_CONFIG` (Phòng ngủ, Phòng tắm, Hướng nhà...) — FE dùng key chuẩn để map Icon.
2. Cung cấp thêm một section "Thông số khác" cho phép user **tự nhập Key và Value tuỳ ý** (ví dụ: Key = "Hầm rượu", Value = "Có").
3. Dữ liệu từ section tự nhập sẽ được FE đóng gói thành chuỗi `"Key: Value"` và đẩy vào mảng `extra_features` trước khi gửi lên BE.
4. Như vậy: Core Keys luôn sạch và có thể map Icon, còn thông số dị biệt của user vẫn được lưu đầy đủ trong `extra_features`.

### Flow 2: Nhập từ File Excel (Backend)
1. Các cột chuẩn trong Excel sẽ được BE map vào đúng key tương ứng.
2. Cột `Thông số khác` (tuỳ chọn) cho phép người dùng nhập thêm, cú pháp: `Nở hậu: Có, Thang máy: 2`.
3. BE tách chuỗi bằng dấu phẩy `,` và lưu vào mảng `extra_features`.

---

## 3. Nhiệm vụ của Frontend (FE To-dos)

> **1. Dùng `ATTRIBUTE_CONFIG` để map Icon:**
> ```typescript
> // constants/listing.ts — ATTRIBUTE_CONFIG đã có sẵn
> // Khi lặp qua attributes, key nào khớp thì lấy đúng config đó ra render
> const config = ATTRIBUTE_CONFIG[key]
> const Icon = config?.icon || Info
> ```

> **2. Xử lý Enum values — nên dùng Dropdown khi nhập:**
> - `direction` và `balcony_direction`: Dropdown 8 hướng.
> - `legal`: Dropdown 4 loại pháp lý.
> - `furniture`: Dropdown 4 loại nội thất.

> **3. Xử lý "Extra Features" (Thông số ngoại lai):**
> ```javascript
> if (attributes?.extra_features?.length > 0) {
>   // Render với Icon mặc định (ví dụ: ✅ hoặc ⭐)
> }
> ```
