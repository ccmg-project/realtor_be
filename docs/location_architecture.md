# Kiến trúc Xử lý Dữ liệu Địa chỉ (Location Architecture)

Tài liệu này ghi chú lại luồng xử lý đồng bộ địa chỉ (Tỉnh/Thành, Quận/Huyện, Phường/Xã) giữa Frontend (FE) và Backend (BE) để đảm bảo dữ liệu chuẩn xác, không bị rác và dễ dàng map vào giao diện.

---

## 1. Cơ sở dữ liệu (Database Schema)
Tại cột `location_json` của bảng `Listing`, cấu trúc JSON chuẩn bắt buộc phải bao gồm cả mã Code và Tên (Name) để FE hiển thị nhanh mà không cần tốn thời gian gọi API Lookup lại:
```json
{
  "province_code": "79",
  "province_name": "Thành phố Hồ Chí Minh",
  "district_code": "760",
  "district_name": "Quận 1",
  "ward_code": "26740",
  "ward_name": "Phường Bến Nghé",
  "street": "Lê Lợi",
  "detail": "45"
}
```
*Ghi chú: Toàn bộ danh mục Tỉnh/Huyện/Xã được chuẩn hoá theo API của `provinces.open-api.vn`.*

---

## 2. Luồng xử lý (Data Flow)

### Flow 1: Người dùng nhập tay trên Web (Tạo mới/Sửa tin đăng)
1. **FE** gọi API `provinces.open-api.vn` để lấy danh sách đưa vào các Dropdown (Select box).
2. Khi User chọn địa chỉ và bấm Submit, **FE** có trách nhiệm đóng gói toàn bộ `code` và `name` vào `location_json` và gửi lên BE thông qua API Tạo/Sửa.
3. **BE** nhận được JSON và lưu thẳng xuống Database, cập nhật luôn chuỗi `address_text` để phục vụ Full-text search.

### Flow 2: Người dùng Import file Excel hàng loạt
1. Người dùng chỉ điền **Tên địa chỉ** (dạng text: "Hồ Chí Minh", "Q1", "Bến Nghé") vào Excel, không biết mã Code. File Excel được upload lên **BE**.
2. **BE** đọc từng dòng và gọi công cụ `LocationMapper` (Đã được nạp sẵn file gốc `vn_locations.json`).
3. `LocationMapper` tiến hành **Chuẩn hoá (Normalize)** và **Khớp mờ (Fuzzy Match)**:
   - Tự động bỏ dấu, xoá từ khoá dư thừa ("Quận", "Phường", "Tp").
   - Nhận diện chữ viết tắt ("HCM", "SG", "HN").
   - Nếu gõ sai chính tả nhẹ (Similarity > 80%), tự động nắn lại cho đúng.
4. `LocationMapper` dò ra được `code` chính xác và tự động bổ sung vào `location_json` rồi mới lưu xuống Database.
5. Nếu người dùng gõ sai quá nặng (VD: "Quận XYZ"), BE sẽ **ném lỗi (Throw Exception)** và Fail luôn dòng đó, từ chối lưu rác vào DB (Strict Validation).

---

## 3. Nhiệm vụ của Frontend (FE To-dos)

Nhờ Backend đã làm phần khó nhất là chuẩn hoá Excel, phía FE hiện tại cần thực hiện các điều chỉnh sau để ăn khớp hoàn hảo:

> **1. Yên tâm sử dụng Code:** 
> Do BE đã đảm bảo 100% dữ liệu (dù là nhập tay hay từ Excel) đều có chứa `province_code`, `district_code`, `ward_code`. Khi FE mở trang **Edit Listing**, bạn chỉ việc lấy trực tiếp các biến `code` này từ `location_json` để set Value mặc định cho Dropdown. Không cần phải dựa dẫm vào thuật toán Auto-heal dò bằng tên (`district_name`) dễ gây lỗi nữa.

> **2. Xoá/Giảm tải Auto-Heal (Tuỳ chọn):**
> Trong file `use-location-data.ts`, đoạn code `useEffect` dò tìm Code bằng `district_name` hoặc `ward_name` nay đã không còn mang tính "sống còn" như trước. Bạn có thể giữ lại như một lớp phòng vệ phụ, nhưng thực tế là BE đã lo phần này rồi.

> **3. Luôn gửi đủ cặp Code + Name khi Submit:**
> Khi FE gọi API Create/Update, hãy chắc chắn payload `location_json` gửi lên BE có chứa đầy đủ cả `province_code`, `province_name`, v.v. Việc lưu cả `name` sẽ giúp hiển thị UI Property Card siêu tốc mà không cần join hay lookup.

> **4. Xử lý hiển thị lỗi Import:**
> Do BE đã áp dụng cơ chế Strict Validation, một số dòng Excel nhập sai địa chỉ sẽ trả về status `failed` kèm message `"Không tìm thấy địa chỉ hợp lệ cho Tỉnh/Huyện/Xã đã nhập..."`. Giao diện màn hình Import của FE cần hiển thị rõ đoạn Message này ra UI để người dùng biết họ đã gõ sai địa chỉ ở ô nào và tự sửa lại file Excel.
