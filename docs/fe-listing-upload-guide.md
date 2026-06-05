# Hướng dẫn FE tích hợp API Tạo Listing (có upload ảnh)

## Tổng quan

API **POST /api/v1/listings** hỗ trợ 2 cách gọi:

| Cách | Content-Type | Dùng khi |
|------|-------------|----------|
| **JSON thuần** | `application/json` | Chỉ tạo listing, không kèm ảnh |
| **Multipart Form** | `multipart/form-data` | Tạo listing **kèm upload ảnh** lên Cloudinary |

---

## Cách 1 — JSON (không có ảnh)

```http
POST /api/v1/listings
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
  "title": "Căn hộ 2PN Quận 7",
  "description": "Căn hộ đẹp, view sông",
  "price": 3500000000,
  "area": 72,
  "listing_type": "sale",
  "property_type": "apartment",
  "status": "active",
  "address_text": "123 Nguyễn Văn Linh, Quận 7, TP.HCM",
  "location_json": { "city": "Ho Chi Minh", "district": "7" },
  "geo": { "lat": 10.73, "lng": 106.72 },
  "tags": ["mới", "hot"],
  "attributes": { "bedrooms": 2, "bathrooms": 1 }
}
```

---

## Cách 2 — Multipart Form (có ảnh) ⭐ Khuyên dùng

> Ảnh sẽ được upload thẳng lên **Cloudinary**. Response trả về URL ảnh trong `media[]`.

```http
POST /api/v1/listings
Authorization: Bearer <access_token>
Content-Type: multipart/form-data
```

### Danh sách fields

| Field | Kiểu | Bắt buộc | Mô tả |
|-------|------|----------|-------|
| `title` | string | ✅ | Tiêu đề listing |
| `listing_type` | `sale` \| `rent` | ✅ | Loại tin |
| `property_type` | string | ✅ | Loại BĐS (ví dụ: `apartment`, `house`) |
| `description` | string | | Mô tả |
| `price` | number | | Giá (VNĐ), mặc định `0` |
| `area` | number | | Diện tích (m²), mặc định `0` |
| `status` | `active` \| `draft` \| `inactive` | | Mặc định `draft` |
| `address_text` | string | | Địa chỉ văn bản |
| `location_json` | JSON string | | Object vị trí |
| `geo` | JSON string | | Object toạ độ |
| `tags` | JSON string | | Array tags |
| `attributes` | JSON string | | Object thuộc tính |
| `files` | File[] | | Ảnh cần upload (nhiều file) |

> ⚠️ **Lưu ý:** Các field `location_json`, `geo`, `tags`, `attributes` phải gửi dưới dạng **chuỗi JSON** (stringify), không phải object.

---

## Ví dụ code FE

### Vanilla JS / Fetch API

```javascript
async function createListing(formData, imageFiles, accessToken) {
  const fd = new FormData();

  // ── Các field text ──────────────────────────────────────────────
  fd.append('title',         formData.title);
  fd.append('listing_type',  formData.listing_type);   // 'sale' | 'rent'
  fd.append('property_type', formData.property_type);  // 'apartment', 'house', ...
  fd.append('description',   formData.description ?? '');
  fd.append('price',         String(formData.price ?? 0));
  fd.append('area',          String(formData.area ?? 0));
  fd.append('status',        formData.status ?? 'draft');
  fd.append('address_text',  formData.address_text ?? '');

  // ── Các field JSON (stringify trước khi append) ─────────────────
  fd.append('location_json', JSON.stringify(formData.location_json ?? {}));
  fd.append('geo',           JSON.stringify(formData.geo ?? {}));
  fd.append('tags',          JSON.stringify(formData.tags ?? []));
  fd.append('attributes',    JSON.stringify(formData.attributes ?? {}));

  // ── File ảnh (có thể append nhiều file) ────────────────────────
  for (const file of imageFiles) {
    fd.append('files', file);
  }

  const response = await fetch('/api/v1/listings', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${accessToken}`,
      // ⚠️ KHÔNG set Content-Type thủ công — browser tự set boundary
    },
    body: fd,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.message);
  }

  return response.json(); // { success, data: ListingResponse }
}
```

### React + Axios

```jsx
import axios from 'axios';

async function createListing(formData, imageFiles, accessToken) {
  const fd = new FormData();

  fd.append('title',         formData.title);
  fd.append('listing_type',  formData.listing_type);
  fd.append('property_type', formData.property_type);
  fd.append('description',   formData.description ?? '');
  fd.append('price',         String(formData.price ?? 0));
  fd.append('area',          String(formData.area ?? 0));
  fd.append('status',        formData.status ?? 'draft');
  fd.append('address_text',  formData.address_text ?? '');
  fd.append('location_json', JSON.stringify(formData.location_json ?? {}));
  fd.append('geo',           JSON.stringify(formData.geo ?? {}));
  fd.append('tags',          JSON.stringify(formData.tags ?? []));
  fd.append('attributes',    JSON.stringify(formData.attributes ?? {}));

  imageFiles.forEach(file => fd.append('files', file));

  const { data } = await axios.post('/api/v1/listings', fd, {
    headers: {
      'Authorization': `Bearer ${accessToken}`,
      'Content-Type': 'multipart/form-data', // axios tự xử lý boundary
    },
  });

  return data; // { success, data: ListingResponse }
}
```

### React — Lấy file từ `<input type="file">`

```jsx
function CreateListingForm() {
  const handleSubmit = async (e) => {
    e.preventDefault();
    const input = e.target.elements.images;
    const imageFiles = Array.from(input.files); // FileList -> Array

    await createListing(
      {
        title: 'Căn hộ 2PN Quận 7',
        listing_type: 'sale',
        property_type: 'apartment',
        price: 3500000000,
        area: 72,
        status: 'active',
        address_text: '123 Nguyễn Văn Linh, Q7',
        location_json: { city: 'Ho Chi Minh', district: '7' },
        geo: { lat: 10.73, lng: 106.72 },
        tags: ['mới', 'hot'],
        attributes: { bedrooms: 2, bathrooms: 1 },
      },
      imageFiles,
      localStorage.getItem('access_token'),
    );
  };

  return (
    <form onSubmit={handleSubmit}>
      {/* ... các input khác ... */}
      <input type="file" name="images" multiple accept="image/*" />
      <button type="submit">Tạo listing</button>
    </form>
  );
}
```

---

## Response mẫu

```json
{
  "success": true,
  "status_code": 200,
  "message": "Success",
  "data": {
    "id": 153,
    "title": "Căn hộ 2PN Quận 7",
    "listing_type": "sale",
    "property_type": "apartment",
    "price": 3500000000,
    "area": 72,
    "status": "active",
    "media": [
      {
        "url": "https://res.cloudinary.com/xxx/image/upload/v.../listings/abc.png",
        "image": "https://res.cloudinary.com/xxx/image/upload/v.../listings/abc.png"
      }
    ]
  }
}
```

> Mảng `media` chứa URL Cloudinary của từng ảnh đã upload. FE dùng `data.media[i].url` để hiển thị ảnh.

---

## Thêm ảnh vào listing đã tồn tại

```http
PUT /api/v1/listings/{listing_id}/uploadimage
Authorization: Bearer <access_token>
Content-Type: multipart/form-data
```

| Field | Kiểu | Bắt buộc | Mô tả |
|-------|------|----------|-------|
| `files` | File[] | ✅ | Ảnh cần thêm vào listing |

```javascript
async function uploadMoreImages(listingId, imageFiles, accessToken) {
  const fd = new FormData();
  imageFiles.forEach(file => fd.append('files', file));

  const response = await fetch(`/api/v1/listings/${listingId}/uploadimage`, {
    method: 'PUT',
    headers: { 'Authorization': `Bearer ${accessToken}` },
    body: fd,
  });

  return response.json();
}
```

---

## Lỗi thường gặp

| HTTP | Nguyên nhân | Xử lý |
|------|------------|-------|
| `401` | Token hết hạn hoặc sai | Refresh token và thử lại |
| `403` | Không có quyền tạo listing | Kiểm tra role user |
| `422` | Thiếu field bắt buộc (`title`, `listing_type`, `property_type`) | Kiểm tra form validation |
| `500` | Lỗi Cloudinary (sai key, hết quota) | Liên hệ backend |

---

## Lưu ý quan trọng

1. **Không set `Content-Type` thủ công** khi dùng `FormData` với Fetch API — browser/axios tự thêm `boundary`.
2. **Stringify các field JSON**: `location_json`, `geo`, `tags`, `attributes` phải là string, không phải object.
3. **Nhiều ảnh**: Gọi `fd.append('files', file)` nhiều lần, không phải `fd.append('files', [file1, file2])`.
4. **Giới hạn file**: Hiện tại backend không giới hạn kích thước — nên validate phía FE trước (khuyến nghị < 5MB/ảnh).
