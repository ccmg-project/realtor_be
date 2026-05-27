# Đề xuất Kiến trúc Xử lý Lỗi Đa ngôn ngữ (i18n Error Handling)

## 1. Vấn đề hiện tại (The Context & Problem)
- Ở thời điểm hiện tại, Frontend đang được cấu hình xử lý lỗi theo Hướng 1: Bóc tách và hiển thị trực tiếp trường `message` từ response của Backend cho các lỗi nghiệp vụ (400, 422).
- Cấu trúc Response hiện tại của Backend:
  ```json
  {
    "success": false,
    "status_code": 400,
    "message": "Email đã tồn tại",
    "details": null
  }
  ```
- **Vấn đề phát sinh:** Nếu trong tương lai Frontend triển khai Đa ngôn ngữ (Ví dụ: User đổi sang giao diện Tiếng Anh), UI sẽ gặp lỗi "râu ông nọ cắm cằm bà kia". Cụ thể, các thành phần UI (nút bấm, tiêu đề) sẽ hiển thị Tiếng Anh, nhưng các câu thông báo lỗi (Toast) sẽ vẫn văng ra Tiếng Việt do Backend đang hardcode trực tiếp Tiếng Việt.

---

## 2. Phân tích 2 Hướng Refactor (Refactor Paths & Trade-offs)

Để hệ thống hoạt động đồng bộ đa ngôn ngữ, Backend và Frontend cần thống nhất lại giao thức. Dưới đây là phân tích chi tiết 2 hướng giải quyết:

### Hướng 1: Backend tự động dịch (Backend Localization)
**Mô tả:** Frontend sẽ gửi kèm header `Accept-Language: en` (hoặc `vi`) trong mọi HTTP Request. Backend đọc header này qua Middleware, tra cứu file từ điển (i18n) ở dưới server, và trả về `message` bằng ngôn ngữ tương ứng.

**Trade-offs (Đánh giá):**
- **Ưu điểm:** 
  - Code FE gần như không cần thay đổi kiến trúc, chỉ thêm đúng 1 interceptor để nhét Header.
  - Phù hợp nếu số lượng ngôn ngữ ít và team Backend sẵn sàng gánh vác việc dịch thuật.
- **Nhược điểm:**
  - Trái với nguyên tắc Tách biệt mối quan tâm (Separation of Concerns). Backend đang gánh một phần logic của UI (câu chữ, ngữ pháp).
  - Khi đội Business/UX muốn thay đổi một câu chữ báo lỗi, Dev Backend phải sửa code và Deploy lại server (rất tốn kém thời gian).
- **Thời gian Refactor ước tính:** **Nhanh (1-2 ngày)**. BE chỉ cần viết 1 Base Middleware để bắt header, tích hợp một thư viện i18n cho Python/FastAPI, và tách các string cứng ra file JSON/YAML.

### Hướng 2: Sử dụng Mã Lỗi (Error Code - Enterprise Standard)
**Mô tả:** Backend ngừng việc trả về câu văn dài dòng cho người dùng. Thay vào đó, cấu trúc `ErrorResponse` phải được bổ sung thêm trường `error_code`. Frontend nhận được mã này sẽ tự động chui vào file `.json` của FE để bốc ra câu dịch Tiếng Việt/Tiếng Anh.
*Ví dụ cấu trúc Response mới:*
```json
{
  "success": false,
  "status_code": 400,
  "error_code": "ERR_EMAIL_EXISTS",
  "message": "Email already exists" // Dòng này giờ đây chỉ dùng để cho Dev đọc debug trong Console, không in ra UI
}
```

**Trade-offs (Đánh giá):**
- **Ưu điểm:**
  - **Chuẩn Công nghiệp (Enterprise Best Practice):** Phân tách tuyệt đối 100%. Backend chỉ xử lý dữ liệu và logic. Toàn bộ UI và chữ nghĩa do Frontend quyết định.
  - Dễ bảo trì và mở rộng: Đội Frontend/Designers có thể linh hoạt thay đổi câu chữ, thêm bao nhiêu ngôn ngữ tùy thích mà không cần réo gọi Backend.
- **Nhược điểm:**
  - Effort refactor ban đầu cực lớn cho Backend.
  - Cần phải xây dựng một Bảng mã lỗi (Error Dictionary) làm tài liệu chuẩn mực để 2 bên FE-BE giao tiếp (Ví dụ: `ERR_INVALID_PASSWORD`, `ERR_CLIENT_HAS_LEASE`).
- **Thời gian Refactor ước tính:** **Lâu (3-5 ngày)**. Yêu cầu BE phải đi vào lõi của Custom Exception Handler, thêm trường `error_code`, sau đó rà soát lại TOÀN BỘ các API/Service đang raise exception để truyền mã code tương ứng vào.

---

## 3. Khuyến nghị (Recommendation)
- **Nếu dự án là Đồ án tốt nghiệp / MVP cần ra mắt gấp:** Khuyến nghị giữ nguyên trạng thái Tiếng Việt hiện tại. Nếu giáo viên bắt buộc phải có Tiếng Anh để demo ngay tuần tới, hãy chọn **Hướng 1** để "chữa cháy".
- **Nếu hướng tới một dự án thực tế, dài hạn, chuẩn chỉnh để đưa vào Portfolio:** Khuyến nghị đội ngũ Backend dành thời gian refactor theo **Hướng 2**. Mặc dù tốn 3-5 ngày đau khổ để rà soát code, nhưng giá trị về sau khi bảo trì và mở rộng dự án là vô giá.
