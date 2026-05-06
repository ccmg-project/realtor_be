# Database Schema

File chính:
- `schema.sql` — schema PostgreSQL cho MVP của Realtor AI Copilot

## Phạm vi
Schema này được chốt theo hướng MVP gọn, ít join, nhưng vẫn đủ cho:
- Auth / RBAC / PBAC
- Multi-tenant isolation
- Listing management
- Client CRM
- Chat / conversation
- Booking
- Search logs
- Price insights
- Admin dashboard metrics
- Import jobs
- Optional agent memory

## Lưu ý
- `users` là bảng trung tâm cho account và broker settings
- `broker_settings` và nhiều metadata được lưu bằng `jsonb` để giảm số bảng ở MVP
- `user_sessions` dùng để revoke refresh token và quản lý đăng nhập
- `search_queries.session_id` liên kết tìm kiếm với chat session
- `daily_stats` dùng cho dashboard tổng hợp nhanh
