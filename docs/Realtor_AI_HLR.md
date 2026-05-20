# Realtor AI Copilot

## Tài liệu yêu cầu mức cao (HLR) - có ưu tiên MVP

**Quy ước ưu tiên**

- `0` = rất quan trọng, nên làm trong MVP
- `1` = quan trọng vừa, nên làm ngay sau MVP hoặc trong vòng lặp tiếp theo
- `2` = để giai đoạn sau / mở rộng

---

## 1. Mục tiêu sản phẩm

**Ưu tiên: 0**

Realtor AI Copilot là nền tảng SaaS hỗ trợ môi giới bất động sản, kết hợp:

- AI Copilot
- CRM nhẹ cho broker
- Search engine cho dữ liệu bất động sản

### Mục tiêu chính

**Ưu tiên: 0**

- Tìm kiếm bất động sản nhanh hơn
- Hiểu nhu cầu khách hàng tốt hơn
- Tư vấn chính xác hơn
- Tăng tỷ lệ chốt deal

---

## 2. Vấn đề cần giải quyết

**Ưu tiên: 0**

1. Dữ liệu lớn (40.000+ listing) khó tìm thủ công
2. Search truyền thống không hiểu ngôn ngữ tự nhiên
3. Môi giới tốn thời gian lọc dữ liệu thay vì tư vấn
4. Thiếu hệ thống theo dõi khách hàng và hành vi
5. Thiếu công cụ phân tích giá để hỗ trợ ra quyết định

---

## 3. Phạm vi giải pháp

**Ưu tiên: 0**
Hệ thống hướng tới các khối chức năng sau:

- Hybrid Search Engine: kết hợp structured search và semantic search
- AI orchestration: điều phối truy vấn và gợi ý
- Broker Context: lưu ngữ cảnh khách hàng và lịch sử tương tác
- Conversation-aware chatbot: hội thoại có nhớ ngữ cảnh
- Feedback-driven ranking: xếp hạng lại theo tín hiệu sử dụng
- Multi-tenant SaaS: nhiều sàn/tổ chức dùng chung nền tảng

---

## 4. Đối tượng người dùng

**Ưu tiên: 0**

| Nhóm         | Vai trò           | Nhu cầu                     |
| ------------ | ----------------- | --------------------------- |
| Broker       | Người dùng chính  | Tìm nhà, tư vấn khách       |
| Tenant Admin | Quản lý sàn       | Quản lý dữ liệu, người dùng |
| Super Admin  | Vận hành hệ thống | Monitoring, cấu hình        |
| Client       | Người mua/bán     | Nhận tư vấn từ broker       |

---

## 5. Phạm vi chức năng chính

**Ưu tiên tổng quan:**

- AI Search & Recommendation: `0`
- Broker CRM (Client Management): `0`
- Conversation System: `0`
- Price Intelligence: `1`
- Booking & Interaction: `0`
- Realtime Chat: `1`
- Admin Dashboard: `1`
- Multi-tenant System: `0`

---

## 6. Kiến trúc tổng thể

### 6.1 Các lớp chính

**Ưu tiên tổng quan:** `0` cho kiến trúc lõi, `1` cho lớp mở rộng

- API Layer (`0`)
- Authentication & Authorization (`0`)
- Conversation Layer (`0`)
- Query Parser (`0`)
- Orchestrator (`1`)
- Agent Layer (`1`)
- Search Engine (Hybrid) (`0`)
- Re-ranking Engine (`1`)
- Broker Context / CRM (`0`)
- Sync Pipeline (`1`)
- Feedback Collector (`1`)
- Analytics & Reporting (`1`)

### 6.2 Nguyên tắc thiết kế

**Ưu tiên: 0**

- Source of truth là database chính
- Search index tách biệt với dữ liệu gốc
- Kiến trúc event-driven cho đồng bộ dữ liệu
- Phân tách dữ liệu theo tenant
- API stateless, hội thoại có state

---

## 7. Kiến trúc dữ liệu

### 7.1 Listing data

**Ưu tiên: 0**
Bao gồm:

- Dữ liệu có cấu trúc: giá, diện tích, vị trí
- Dữ liệu bán cấu trúc: attribute
- Dữ liệu phi cấu trúc: mô tả

### 7.2 Geo data

**Ưu tiên: 1**
Bổ sung bắt buộc:

```json
{
  "geo": {
    "lat": 0,
    "lng": 0
  }
}
```

### 7.3 Broker context

**Ưu tiên: 0**

```json
{
  "broker_id": "",
  "active_clients": [],
  "recent_searches": [],
  "preferences": [],
  "interaction_history": []
}
```

### 7.4 Price intelligence data

**Ưu tiên: 1**
Dữ liệu suy diễn:

- Giá trung bình theo khu vực
- Giá/m²
- Xu hướng giá

---

## 8. AI & Search System

### 8.1 Hybrid search

**Ưu tiên: 0**
Kết hợp:

- Structured filter: giá, khu vực, diện tích, loại BĐS
- Semantic search: hiểu ý nghĩa truy vấn

### 8.2 Query parser

**Ưu tiên: 0**
Ví dụ:

- Input: `3 tỷ Thủ Đức gần Vinhome`
- Output:

```json
{
  "filters": {},
  "semantic": "",
  "intent": "search_property"
}
```

### 8.3 Re-ranking

**Ưu tiên: 1**
Điểm xếp hạng có thể xét:

- semantic match
- price fit
- location fit
- history
- feedback

### 8.4 Feedback loop

**Ưu tiên: 1**
Theo dõi:

- click
- call
- skip
- booking

---

## 9. Conversation System

### 9.1 Stateful chat

**Ưu tiên: 0**
Lưu trạng thái:

```json
{
  "last_results": [],
  "selected_listing": null,
  "current_client": null,
  "intent": ""
}
```

### 9.2 Khả năng

**Ưu tiên: 0**

- Hỏi tiếp theo ngữ cảnh
- So sánh listing
- Tư vấn nâng cao
- Hỏi đáp follow-up

### 9.3 Memory

**Ưu tiên: 0**

- Session memory: ngắn hạn
- Broker context: dài hạn

---

## 10. Broker CRM

### 10.1 Quản lý khách hàng

**Ưu tiên: 0**

- Lưu thông tin khách
- Budget, khu vực, nhu cầu
- Trạng thái deal

### 10.2 Tracking hành vi

**Ưu tiên: 0**

- Đã xem gì
- Đã từ chối gì
- Đã đặt lịch gì

### 10.3 Gợi ý thông minh

**Ưu tiên: 1**

- Listing mới phù hợp client
- Căn tương tự đã xem

---

## 11. Price Intelligence

### 11.1 Chức năng

**Ưu tiên: 1**

- Đánh giá giá listing
- So sánh giá khu vực
- Gợi ý giá hợp lý

### 11.2 Use case

**Ưu tiên: 1**

- `Căn này có overpriced không?`

---

## 12. Map & Geo Features

### 12.1 Map view

**Ưu tiên: 2**

- Hiển thị listing trên bản đồ
- Filter theo khu vực

### 12.2 Nearby search

**Ưu tiên: 2**

- `gần trường học`
- `gần Vinhome`

### 12.3 Price heatmap

**Ưu tiên: 2**

- Giá theo khu vực
- Mật độ listing

---

## 13. Booking System

### 13.1 Chức năng

**Ưu tiên: 0**

- Đặt lịch xem nhà
- Quản lý lịch hẹn

### 13.2 Dữ liệu

**Ưu tiên: 0**

```json
{
  "listing_id": "",
  "broker_id": "",
  "client_name": "",
  "time": "",
  "status": ""
}
```

---

## 14. Realtime Chat

### 14.1 Use case

**Ưu tiên: 1**

- Broker ↔ Client
- Broker ↔ Broker

### 14.2 Chức năng

**Ưu tiên: 1**

- Chat realtime
- Gửi listing
- Thông báo

---

## 15. Admin System

### 15.1 Vai trò

**Ưu tiên: 0**

- Super Admin
- Tenant Admin
- Broker

### 15.2 Dashboard

**Ưu tiên: 1**
Tenant Admin cần xem:

- số search
- top listing
- conversion rate
- broker activity

### 15.3 Quản trị dữ liệu

**Ưu tiên: 0**

- Quản lý listing
- Quản lý user
- Quản lý agent config

---

## 16. Authentication & RBAC

### 16.1 Auth

**Ưu tiên: 0**

- Email/password
- JWT token-based auth

### 16.2 Roles

**Ưu tiên: 0**

- `SUPER_ADMIN`
- `TENANT_ADMIN`
- `BROKER`

### 16.3 Permissions

**Ưu tiên: 0**

- `search_listing`
- `manage_client`
- `view_analytics`
- `manage_users`

### 16.4 Multi-tenant security

**Ưu tiên: 0**

- User chỉ truy cập dữ liệu cùng tenant
- Isolate dữ liệu theo tenant

---

## 17. Sync Pipeline

**Ưu tiên: 1**
Luồng đề xuất:

```text
MongoDB → Event → Queue → Worker → Qdrant
```

Tính năng cần có:

- retry
- batch processing
- dead letter queue
- monitoring

---

## 18. Multi-Tenant SaaS

### 18.1 Isolation

**Ưu tiên: 0**

- `tenant_id` trong mọi dữ liệu
- API key riêng

### 18.2 Config

**Ưu tiên: 1**

- Bật/tắt agent
- Branding
- Giới hạn usage

### 18.3 Onboarding

**Ưu tiên: 1**

- Import data
- Index dữ liệu
- Validate
- Go live

---

## 19. Analytics & Monitoring

### 19.1 Metrics

**Ưu tiên: 1**

- search latency
- accuracy
- conversion rate
- DAU

### 19.2 System monitoring

**Ưu tiên: 1**

- queue length
- sync lag
- error rate

---

## 20. KPI

**Ưu tiên: 1**

- Top 5 kết quả đúng ≥ 80%
- Latency < 2s
- Sync lag < 5 phút
- Broker usage > 60%

---

## 21. Rủi ro

**Ưu tiên: 1**

- Query parser sai
- Data không sạch
- Sync lệch
- Latency cao

---

## 22. Giới hạn

**Ưu tiên: 1**

- Không thay thế môi giới
- Không thay thế tư vấn pháp lý
- Phụ thuộc dữ liệu từ sàn

---

## 23. Roadmap

### Phase 1

**Ưu tiên: 0**

- Data + Search

### Phase 2

**Ưu tiên: 1**

- Agent + Chatbot

### Phase 3

**Ưu tiên: 1**

- CRM + Ranking

### Phase 4

**Ưu tiên: 2**

- SaaS + Admin

### Phase 5

**Ưu tiên: 2**

- AI nâng cao

---

## 24. Kết luận

**Ưu tiên: 0**
Đây không phải chỉ là một chatbot AI.

Mục tiêu đúng hơn là:
**AI-powered Real Estate CRM SaaS**

### Bước tiếp theo đề xuất

**Ưu tiên: 0**

1. Thiết kế ERD full system
2. Thiết kế API FastAPI
3. Xây query parser
4. Xây search API
5. Xây conversation layer
