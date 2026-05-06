# CCMG Chatbot — Architecture Summary

## 1. Mục tiêu dự án

CCMG Chatbot là một hệ thống trợ lý học tập RAG chuyên biệt cho ôn thi Chứng chỉ Hành nghề Môi giới Bất động sản. Dự án tập trung vào 3 giá trị chính:

- Tra cứu và giải thích quy định pháp luật liên quan đến bất động sản.
- Hỗ trợ học viên ôn thi bằng câu trả lời có căn cứ, trích dẫn rõ ràng.
- Quản lý dữ liệu luật, lịch sử hội thoại, và truy xuất ngữ nghĩa theo ngữ cảnh.

Hệ thống được thiết kế để phục vụ cả người dùng cuối qua API/UI và developer/agent thông qua cấu trúc module rõ ràng, dễ mở rộng.

## 2. Bức tranh tổng thể

Kiến trúc của dự án chia thành 5 lớp chính:

1. **Presentation layer**
   - FastAPI backend.
   - Các router cho chat, search, health, data management.

2. **Agent layer**
   - LangGraph StateGraph điều phối luồng xử lý hội thoại.
   - `LegalAgent` là lớp orchestration trung tâm.
   - Phân loại query, truy xuất tài liệu, viết lại câu hỏi, sinh câu trả lời.

3. **Service layer**
   - `SearchService`, `QdrantManager`, `EmbeddingService`.
   - `ChatHistoryService`, `LawIngestionService`, `HealthService`.

4. **Persistence layer**
   - Qdrant cho vector search và chunk metadata.
   - MongoDB cho session/chat history và checkpoint.

5. **Data layer**
   - Tài liệu gốc `.docx` trong `data/raw/`.
   - Chunk JSON chuẩn hóa trong `data/law_chunks/`.

## 3. Cấu trúc thư mục quan trọng

### `app/`

Đây là lõi backend. Các nhánh chính:

- `app/main.py`: entrypoint FastAPI, mount routers, CORS, lifespan.
- `app/agents/`: agent logic, prompts, LLM provider, graph, tools.
- `app/services/`: business logic cho search, ingest, history, health.
- `app/repositories/`: truy cập MongoDB và chat history persistence.
- `app/routers/`: API endpoint layer.
- `app/schemas/`: schema request/response cho API.
- `app/utils/`: đọc DOCX, chunk luật, lọc truy vấn.
- `app/core/`: exceptions, logger, lifespan, security placeholder.
- `app/config/`: settings đọc từ `.env`.

### `data/`

- `data/raw/`: file luật gốc.
- `data/law_chunks/`: chunk đã xử lý để ingest/search.

### `ui/`

- `streamlit_app.py`: giao diện web cho chat, search, ingest.

### `tests/`

- Kiểm thử API, agent, history, chunking, query filters và integration checks.

### `docs/`

- Tài liệu kiến trúc, plan, history triển khai.

## 4. Luồng xử lý chat

Luồng chat là trung tâm của hệ thống:

1. User gửi request vào `POST /chat/`.
2. Router chuyển request cho `LegalAgent`.
3. Agent đảm bảo session MongoDB tồn tại.
4. LangGraph nhận state và đi qua các node:
   - `extract_query`
   - `classify_query`
   - `retrieve`
   - `grade_documents`
   - nếu cần thì `rewrite_query`
   - `summarize_history` nếu hội thoại dài
   - `generate`
   - `finalize`
5. Kết quả được trả về cùng sources và được lưu lại vào lịch sử chat.

### Phân loại câu hỏi

Hệ thống ưu tiên heuristic để giảm chi phí LLM:

- `greeting`: chào hỏi, giới thiệu, small talk.
- `mcq`: câu hỏi trắc nghiệm.
- `lookup`: tra cứu điều/khoản/điểm cụ thể.
- `concept`: câu hỏi khái niệm hoặc giải thích quy định.
- `general_chat`: câu hỏi ngoài phạm vi luật, nếu cần.

### Retrieval

- `lookup` ưu tiên lọc metadata chính xác.
- `mcq` và `concept` dùng dense/hybrid retrieval.
- Nếu tài liệu chưa đủ tốt, query được rewrite rồi truy xuất lại.
- Cơ chế chấm relevance giúp hạn chế trả lời dựa trên context yếu.

## 5. Luồng ingest dữ liệu

Pipeline ingest được thiết kế theo hướng idempotent và có cấu trúc:

1. Upload file `.docx`.
2. `docx_reader` trích xuất nội dung.
3. `LawChunker` tách văn bản theo:
   `Chương > Mục > Điều > Khoản > Điểm`.
4. Metadata được gắn đầy đủ cho từng chunk.
5. `EmbeddingService` tạo vector biểu diễn.
6. `QdrantManager` lưu chunk vào vector DB với `point_id` sinh từ `chunk_id` để tránh trùng lặp.

## 6. Dữ liệu và cách tổ chức chunk

Bộ dữ liệu gồm nhiều văn bản luật quan trọng cho ôn thi CCMG, nổi bật là:

- Luật Đất đai 2024
- Luật Nhà ở 2023
- Luật Kinh doanh bất động sản 2023
- Bộ luật Dân sự 2015
- Luật Xây dựng 2014
- Luật Phòng, chống rửa tiền 2022
- Các luật thuế liên quan
- Luật Đầu tư 2025

Mỗi chunk có:

- `id`
- `content`
- `metadata`

Metadata chứa thông tin như `law_id`, `law_title`, `article_no`, `clause_no`, `point_letter`, `exact_citation`, ... giúp filter chính xác khi search.

## 7. Search & retrieval strategy

Hệ thống search không chỉ là semantic search đơn lẻ mà được thiết kế theo hướng hybrid:

- Dense search bằng embedding.
- Sparse search kiểu BM25.
- ColBERT rerank cho chất lượng cao hơn nếu bật.
- RRF fusion để hợp nhất kết quả.

Điều này phù hợp với bài toán pháp luật vì người dùng thường cần:

- tra chính xác điều khoản,
- truy xuất theo tên luật,
- tìm theo cụm từ gần nghĩa,
- và vẫn phải giữ độ tin cậy cao.

## 8. Lưu lịch sử hội thoại

MongoDB được dùng cho:

- Session chat.
- Message history.
- Checkpoint cho LangGraph.

Điều này giúp hệ thống:

- giữ mạch hội thoại,
- hỗ trợ follow-up questions,
- tóm tắt history khi cuộc trò chuyện dài,
- và phục vụ debug/audit.

## 9. API surface

Các endpoint chính:

- `GET /` — thông tin server.
- `GET /health` — kiểm tra Qdrant và MongoDB.
- `POST /chat/` — hỏi đáp với agent.
- `POST /search/` — semantic/hybrid search.
- `POST /data/chunk-law` — chunk tài liệu.
- `POST /data/ingest-law` — chunk + embed + ingest.
- Một số endpoint bổ trợ khác tùy router.

## 10. Khởi động và vận hành

### Local dev

- Backend: `uvicorn app.main:app --reload ...`
- UI: `streamlit run ui/streamlit_app.py`

### Docker

- Có Dockerfile và docker-compose để đóng gói và chạy toàn hệ thống.

### Startup behavior

- `lifespan` prewarm model và agent.
- Service singleton được tạo qua dependency injection.
- `.env` là nguồn cấu hình trung tâm.

## 11. Testing strategy

Dự án có test coverage theo nhiều tầng:

- API integration tests.
- Unit tests cho agent, history service, chunker, filters.
- Integration checks với Qdrant khi có dữ liệu live.

Pattern test thiên về fake/in-memory thay vì phụ thuộc service ngoài, giúp test ổn định hơn.

## 12. Điểm thiết kế đáng chú ý

- Chunk ID và Qdrant point ID được thiết kế idempotent.
- Query classification bằng heuristic giúp tiết kiệm LLM call.
- Agent có cơ chế retry/rewrite khi retrieval chưa đủ tốt.
- Tài liệu pháp luật được chunk theo đúng cấu trúc pháp điển Việt Nam.
- Hệ thống phù hợp để mở rộng thêm luật mới, nguồn tri thức mới, hoặc thay đổi LLM provider mà không cần sửa nhiều code.

## 13. Điểm bắt đầu khi phát triển tiếp

Nếu muốn mở rộng dự án, thứ tự đọc nên là:

1. `app/main.py`
2. `app/agents/graph.py`
3. `app/services/search_service.py`
4. `app/services/qdrant_service.py`
5. `app/services/law_ingest_service.py`
6. `app/utils/law_chunker.py`
7. `app/routers/`
8. `tests/`

## 14. Kết luận

CCMG Chatbot là một kiến trúc RAG chuyên biệt, có tổ chức tốt và tập trung vào tính chính xác pháp lý. Điểm mạnh lớn nhất của dự án là cách kết hợp:

- chunking pháp lý có cấu trúc,
- retrieval có metadata filter,
- agent orchestration bằng LangGraph,
- và persistence cho hội thoại.

Tài liệu này là bản tóm lược để dùng làm điểm khởi đầu cho các task phát triển, review, refactor, hoặc thiết kế dự án mới theo cùng phong cách.
