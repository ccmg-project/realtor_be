# mem0-langgraph

Ví dụ đơn giản về chatbot có bộ nhớ, dùng:

- **Postgres** để lưu lịch sử hội thoại
- **Qdrant** để lưu memory semantic
- **LangGraph** để điều phối luồng xử lý
- **Gemini 2.5 Flash Lite** để sinh câu trả lời
- **Mem0 OSS** để quản lý memory

## Ý tưởng chính

1. Người dùng gửi tin nhắn mới.
2. Lưu tin nhắn vào Postgres.
3. Mem0 đọc lại memory liên quan từ Qdrant.
4. Ghép lịch sử gần nhất + memory liên quan vào context.
5. LLM tạo câu trả lời.
6. Mem0 trích xuất và lưu thêm các fact đáng nhớ.
7. Summary ngắn của hội thoại được cập nhật để giảm phụ thuộc vào history dài.

## Cách đọc code

- `main.py`: điểm chạy chính
- `database.py`: lưu và đọc hội thoại từ Postgres
- `summary_store.py`: lưu summary hội thoại ngắn
- `memory_policy.py`: trích xuất fact đáng nhớ
- `mem0_client.py`: cấu hình Mem0 OSS
- `graph.py`: LangGraph workflow

## Biến môi trường

- `DATABASE_URL`: chuỗi kết nối Postgres
- `QDRANT_URL`: mặc định `http://localhost:6333`
- `QDRANT_API_KEY`: nếu Qdrant của bạn có auth
- `QDRANT_COLLECTION`: tên collection, mặc định `memories`
- `GOOGLE_API_KEY`: key cho Gemini
- `GEMINI_MODEL`: mặc định `gemini-2.5-flash-lite`
- `HF_EMBEDDING_MODEL`: mặc định `BAAI/bge-m3`

## Ghi chú

Code được giữ đơn giản để dễ đọc và dễ bảo trì. Mục tiêu là minh hoạ đúng kiến trúc, không tối ưu cho production phức tạp.

## Ghi chú mở rộng

- Summary hội thoại giúp giảm việc nhồi toàn bộ lịch sử vào prompt.
- Memory policy tách riêng phần trích xuất fact để dễ thay đổi sau này.
- Mem0 vẫn là lớp memory chính, còn LangGraph chỉ lo điều phối luồng.
