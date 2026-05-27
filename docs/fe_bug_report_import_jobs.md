# Báo cáo xử lý lỗi (Bug Report): Lỗi Route /import-jobs bị đè bởi /{listing_id}

**Ngày báo cáo:** 25/05/2026
**Dự án:** Realtor_BE
**Thành phần:** `app/api/routers/listing.py`

## Mô tả lỗi (Bug Description)
Khi Frontend (FE) tích hợp tính năng "Lịch sử Import", việc gọi API `GET /api/v1/listings/import-jobs` (và cả kèm theo params như `?limit=10&offset=0`) luôn trả về lỗi **`422 Unprocessable Entity (Validation Error)`**.
Lỗi này xảy ra ngay lập tức và ngăn FE nhận được danh sách Import Jobs.

## Nguyên nhân gốc rễ (Root Cause)
FastAPI (và Starlette) phân giải (match) URL route theo thứ tự từ trên xuống dưới dựa theo file định nghĩa.

Trong file `app/api/routers/listing.py` cũ, thứ tự định nghĩa route như sau:
1. `@listing_router.get("/{listing_id}")`
2. ...các hàm khác...
3. `@listing_router.get("/import-jobs")`

Khi request `GET /api/v1/listings/import-jobs` bay vào server:
- Nó đi qua danh sách router từ trên xuống.
- Khớp ngay với pattern `/{listing_id}` (vì `"import-jobs"` cũng được tính là một path parameter dạng chuỗi).
- Tuy nhiên, biến `listing_id: int` trong hàm `get_listing` ép kiểu chuỗi `"import-jobs"` sang số nguyên `int` không thành công.
- Kết quả: Pydantic ném ra `ValidationError` (422) trước khi chạy bất kỳ logic nào bên trong. Route thật sự là `/import-jobs` nằm ở bên dưới không bao giờ được kích hoạt (Shadowed Route).

## Cách giải quyết (Resolution)
Đã tiến hành đổi thứ tự ưu tiên của các API tĩnh (static path) lên trên các API động (dynamic path). 
Cụ thể, chuyển các khai báo:
- `@listing_router.get("/import-jobs")`
- `@listing_router.get("/import-jobs/{job_id}")`

Lên **trước** đoạn khai báo:
- `@listing_router.get("/{listing_id}")`

Sau khi cập nhật, FastAPI sẽ ưu tiên match chính xác `/import-jobs` trước, nếu không khớp mới bắt đầu fall back về các pattern động như `/{listing_id}`.

## Bài học kinh nghiệm cho BE
Luôn luôn đặt các Route tĩnh (Static routes) lên phía trên cùng của file Router, và các Route chứa parameter (Dynamic routes) xuống phía dưới cùng để tránh bị "nhận diện nhầm" (Route shadowing). 

**Trạng thái:** Đã fix (Resolved).

---

## Cập nhật bổ sung: File dữ liệu mẫu (Sample Data Template)
Nhằm giúp nâng cao trải nghiệm người dùng cuối (Broker/Admin) khi sử dụng tính năng Import Hàng Loạt, hệ thống đã cung cấp sẵn một file Excel mẫu chứa cấu trúc cột chuẩn (Title, Price, Area, Status, v.v.).

*   **Vị trí file:** `realtor_fe/public/template.xlsx`
*   **Cách Frontend sử dụng:** Frontend đã gắn đường dẫn `/template.xlsx` vào nút "Tải file mẫu" ở giao diện trang Import. Người dùng có thể tải về, điền data theo đúng định dạng và upload ngược lại lên hệ thống vô cùng tiện lợi.
