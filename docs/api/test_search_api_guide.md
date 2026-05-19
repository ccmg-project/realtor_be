# Hướng dẫn test API search

Tài liệu này mô tả đúng những gì hiện tại API search đang hỗ trợ và cách test theo dữ liệu đã normalize trong `reference/normalized-data.json`.

## 1) Endpoint đang dùng

Search hiện đi qua một endpoint chính:

- `POST /api/v1/search`

Ngoài ra còn có endpoint feedback:

- `POST /api/v1/search/feedback`

Lưu ý quan trọng:

- `POST /api/v1/search` hiện trả thêm `search_query_id` trong response
- ID này dùng trực tiếp cho `POST /api/v1/search/feedback`

## 2) Cách search hoạt động

Luồng search trong Epic 5 sẽ đi theo hướng sau:

1. Nhận `query_text` từ user
2. Dùng LLM để trích xuất `query_text` thành các filter có thể query trong DB
3. Chuẩn hóa filter thành payload search
4. Query dữ liệu listings theo tenant hiện tại
5. Trả về danh sách listing và metadata phân trang

Lưu ý quan trọng:

- LLM không trả về keyword mơ hồ để search full-text chính
- LLM sẽ map trực tiếp sang các field có thể filter trong `app/models/listing.py`
- `location_json` chỉ là một field filter trong số các field khác, không phải trọng tâm riêng

Các field search hiện đang được support trong code:

- `status`
- `listing_type`
- `property_type`
- `min_price`, `max_price`
- `min_area`, `max_area`
- `location_json`
  - `province`
  - `district`
  - `ward`
  - `street`
  - `number`
- `tag`
- `min_front`, `max_front`
- `min_room`, `max_room`
- `min_toilet`, `max_toilet`
- `min_floor`, `max_floor`
- `limit`
- `offset`
- `sort_by`
- `sort_order`

## 3) Ví dụ LLM trích xuất query

Ví dụ user nhập:

> tôi muốn kiếm nhà ở Thủ Đức giá khoảng 5 tỷ

Filter dự kiến nên trích ra được là:

```json
{
  "property_type": "house",
  "location_json": {
    "district": "Thủ Đức"
  },
  "max_price": 5000000000
}
```

Nếu câu query có thêm thông tin rõ hơn, ví dụ:

> tôi muốn kiếm nhà phố ở phường Bình Thọ, Thủ Đức giá từ 4 đến 5 tỷ, có ô tô vào được

thì filter có thể là:

```json
{
  "property_type": "house",
  "location_json": {
    "district": "Thủ Đức",
    "ward": "Bình Thọ"
  },
  "min_price": 4000000000,
  "max_price": 5000000000,
  "tag": "Ô tô"
}
```

## 4) Cấu trúc dữ liệu listing đúng

Theo `app/models/listing.py`, listing có các field có thể filter trực tiếp như:

- `title`
- `description`
- `price`
- `area`
- `listing_type`
- `property_type`
- `status`
- `address_text`
- `location_json`
- `tags`
- `attributes`

Vì vậy search nên ưu tiên map query text sang các field này, thay vì chỉ xử lý theo địa chỉ.

## 4) Dữ liệu mẫu để test

File tham chiếu:

- `reference/normalized-data.json`

Một vài listing mẫu trong file này rất hợp để test:

- `Lê Văn Quới`
- `Đường số 40`
- `Ngô Chí Quốc`
- `Đỗ Xuân Hợp`
- `Võ Văn Hát`
- `Quốc Lộ 1K`
- `Lò Lu`

Các listing này có thể test theo:

- keyword trong `query_text`
- khoảng giá
- diện tích
- tags
- `location_json`

## 5) Ví dụ query text -> filter

Luồng search tương lai của Epic 5 sẽ là:

1. User nhập `query_text`
2. LLM tách ra các field filter hợp lệ theo `Listing`
3. Service query DB với filter đó
4. Trả kết quả cho user

Ví dụ:

> tôi muốn kiếm nhà ở Thủ Đức giá khoảng 5 tỷ

Filter hợp lý hơn nên là:

```json
{
  "property_type": "house",
  "location_json": {
    "district": "Thủ Đức"
  },
  "max_price": 5000000000
}
```

Nếu muốn rõ hơn, ví dụ:

> tôi muốn kiếm nhà ở phường Bình Thọ, Thủ Đức giá từ 4 đến 5 tỷ, có ô tô vào được

thì filter có thể là:

```json
{
  "property_type": "house",
  "location_json": {
    "district": "Thủ Đức",
    "ward": "Bình Thọ"
  },
  "min_price": 4000000000,
  "max_price": 5000000000,
  "tag": "Ô tô"
}
```

### Body search cơ bản

```json
{
  "query_text": "Lê Văn Quới",
  "limit": 20,
  "offset": 0
}
```

### Body search nhiều filter

```json
{
  "query_text": "Đặng Văn Bi",
  "status": "active",
  "listing_type": "sale",
  "property_type": "house",
  "min_price": 1000000000,
  "max_price": 5000000000,
  "min_area": 50,
  "max_area": 150,
  "location_json": {
    "province": "79",
    "district": "762",
    "ward": "26827",
    "street": "Đặng Văn Bi",
    "number": "163"
  },
  "tag": "Ô tô",
  "min_front": 4,
  "max_front": 8,
  "min_room": 1,
  "max_room": 3,
  "min_toilet": 1,
  "max_toilet": 2,
  "min_floor": 1,
  "max_floor": 5,
  "limit": 20,
  "offset": 0,
  "sort_by": "created_at",
  "sort_order": "desc"
}
```

## 6) Request mẫu bằng curl

```bash
curl -X POST "http://localhost:8000/api/v1/search" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "query_text": "Đặng Văn Bi",
    "status": "active",
    "listing_type": "sale",
    "property_type": "house",
    "min_price": 1000000000,
    "max_price": 5000000000,
    "min_area": 50,
    "max_area": 150,
    "location_json": {
      "province": "79",
      "district": "762",
      "ward": "26827",
      "street": "Đặng Văn Bi",
      "number": "163"
    },
    "tag": "Ô tô",
    "min_front": 4,
    "max_front": 8,
    "min_room": 1,
    "max_room": 3,
    "min_toilet": 1,
    "max_toilet": 2,
    "min_floor": 1,
    "max_floor": 5,
    "limit": 20,
    "offset": 0,
    "sort_by": "created_at",
    "sort_order": "desc"
  }'
```

## 7) Search feedback

Endpoint feedback hiện có:

- `POST /api/v1/search/feedback`

Endpoint này dùng để ghi nhận phản hồi của broker sau khi search, ví dụ:

- `click`: click vào một listing trong kết quả search
- `save`: lưu/quan tâm listing
- `dismiss`: bỏ qua listing
- `not_relevant`: kết quả không liên quan

Body mẫu:

```json
{
  "search_query_id": 1001,
  "listing_id": 2002,
  "feedback_type": "click"
}
```

Lưu ý:

- `search_query_id` lấy trực tiếp từ response của `POST /api/v1/search`
- `listing_id` có thể để trống nếu feedback không gắn với listing cụ thể
- `feedback_type` hiện là enum typed, chỉ nhận một trong các giá trị hợp lệ ở trên
- Endpoint này ghi log theo kiểu best-effort, nên nếu lưu log lỗi thì search chính không bị ảnh hưởng

### Swagger test nhanh cho feedback

1. Mở Swagger UI của backend, thường là `http://localhost:8000/docs`
2. Tìm nhóm `search`
3. Chọn `POST /api/v1/search/feedback`
4. Bấm `Try it out`
5. Nhập body mẫu, ví dụ:

```json
{
  "search_query_id": 1001,
  "listing_id": 2002,
  "feedback_type": "click"
}
```

6. Bấm `Execute`
7. Kiểm tra response:
   - `200 OK`
   - `success = true`
   - `data.saved = 1` nếu log được lưu

### Test flow đúng trong Swagger

Để test feedback đúng nghĩa, nên làm theo thứ tự:

1. Gọi `POST /api/v1/search`
2. Copy `search_query_id` từ dữ liệu lưu trong DB hoặc từ hệ thống test nếu API sau này trả về ID
3. Gọi `POST /api/v1/search/feedback` với `search_query_id` đó
4. Thử đổi `feedback_type` sang `save`, `dismiss`, hoặc `not_relevant` để xác nhận backend chấp nhận enum

## 8) Những gì nên verify khi test

Sau khi gọi search, kiểm tra:

- response status là `200`
- `success` là `true`
- `data.items` có listing trả về
- `data.total` đúng số lượng match
- `location_json` lọc đúng theo `province/district/ward/street/number`
- filter giá, diện tích, tag, attributes hoạt động đúng
- listing soft-delete không xuất hiện
- kết quả chỉ nằm trong tenant hiện tại

## 9) Case test nên thử

### Case A — search theo `location_json`

```json
{
  "query_text": "Ngô Chí Quốc",
  "location_json": {
    "district": "762",
    "ward": "26797"
  },
  "limit": 5,
  "offset": 0
}
```

### Case B — search theo bộ filter đầy đủ

```json
{
  "query_text": "nhà quận 9",
  "status": "active",
  "listing_type": "sale",
  "property_type": "house",
  "min_price": 4000000000,
  "max_price": 10000000000,
  "min_area": 40,
  "max_area": 150,
  "limit": 10,
  "offset": 0
}
```

### Case C — query rỗng, chỉ filter

```json
{
  "status": "active",
  "listing_type": "sale",
  "limit": 20,
  "offset": 0
}
```

## 10) Tài khoản test

Nếu hệ thống của bạn có seed sẵn tenant admin thì dùng tài khoản đó để test. Tài liệu này không phụ thuộc cứng vào một email cụ thể, vì phần seed có thể thay đổi theo môi trường.

## 11) Ghi nhớ nhanh

- Endpoint chính: `POST /api/v1/search`
- Filter vị trí đúng: `location_json`
- Search hỗ trợ thêm: price, area, tag, front, room, toilet, floor
- Feedback endpoint: `POST /api/v1/search/feedback`

Nếu bạn muốn, mình có thể viết lại luôn tài liệu này theo kiểu ngắn gọn hơn, dạng checklist test cho QA để dùng ngay.
