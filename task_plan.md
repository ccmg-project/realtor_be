# Task plan — Epic 6 task 6.2 orchestration design

## Goal

Lên plan triển khai TASK 6.2 cho Epic 6: tách chat orchestration thành một layer riêng dựa trên LangGraph để quản lý luồng LLM, đủ rõ để nhận input, load context, chọn nguồn tri thức, compose response, và persist trace/message mà không làm router phình ra.

## Scope for this session

- Đọc kỹ Epic 6 task 6.2, docs kiến trúc, inventory API, và code hiện tại ở `app/`.
- Xác định gap thực tế giữa current chat service/router và orchestration flow mà task 6.2 yêu cầu.
- Chốt design MVP cho orchestrator graph/pipeline, state contract, context loading, response composition, và persistence.
- Ghi lại plan theo cấu trúc thư mục hiện có để sau này implement không phải sửa kiến trúc lớn.

## Research notes so far

- `app/services/chat.py` hiện chỉ xử lý session lifecycle + append message, chưa có orchestrator step riêng.
- `app/api/routers/chat.py` đã mỏng hơn trước, nhưng vẫn chưa có flow AI/orchestration thật; endpoint `POST /chat/messages` chỉ lưu user message.
- `app/services/search.py` có thể tái sử dụng làm retrieval source cho chat vì nó đã đi qua `ListingDatabaseService.list_by_tenant(...)` và có logging query/feedback.
- `app/repositories/client_repository.py` và `app/services/client.py` đã có client context để reuse cho chat: summary, preference_json, interaction_json, recent listings.
- `app/models/chat.py` đã có `summary_text` và `context_json`, đủ để giữ state nhẹ cho orchestration/memory mà chưa cần bảng mới.
- Repo hiện chưa có thư mục `app/orchestrator/`; Epic 6 task 6.2 cần xác định tối thiểu package / module nào nên được tạo trước khi code.
- Theo kiến trúc trong `docs/architecture/fastapi_llm_project_structure_plan.md`, orchestration phải tách khỏi service/repository và router chỉ nên gọi service.
- Trong `docs/plan/api_inventory.md`, `/chat` hiện mới dừng ở session/message lifecycle; orchestration/AI response vẫn là backlog phù hợp cho TASK 6.2.

## Current hypotheses

- TASK 6.2 phải dùng LangGraph để biểu diễn luồng LLM/chat, không chỉ là pipeline thủ công.
- LangGraph sẽ đóng vai trò orchestrator core; service chỉ lo access control, persistence, và call graph.
- Router không nên biết về prompt registry, retrieval logic, hay LLM provider; chỉ service/orchestrator layer mới xử lý.
- `SearchService` là nguồn retrieval ổn định cho listing context, còn `ClientService`/client repository là nguồn CRM context.
- Nếu thêm `app/orchestrator/`, nên ưu tiên `state/`, `graphs/`, `nodes/`, và `prompts/` tối thiểu theo hướng LangGraph thay vì mở rộng quá sớm.
- Persist assistant response + metadata nên nằm ở service/orchestrator boundary, không làm router ghi nhiều bước.

## Phases

### Phase 1 — Map current chat orchestration surface [completed]
- Read chat router/service/schema/repository and related client/search modules.
- Compare code hiện tại với Epic 6 task 6.2.
- Identify where orchestration is missing and which layer should own each responsibility.
- Result: current code only covers session lifecycle, not response orchestration.

### Phase 2 — Define MVP orchestration contract [in_progress]
- Chốt input/output state cho chat orchestrator (`session_id`, `tenant_id`, `broker_user_id`, `client_id`, `message_text`, `history`, `retrieved_context`, `response_text`, `trace_meta`).
- Quyết định LangGraph node/step tối thiểu: session loader, context assembler, retrieval step, response composer, persistence step.
- Chốt cách tách context theo source: session history, client context, search/listing context.
- Result expected: contract đủ rõ để implement mà không đổi router.

### Phase 3 — Implementation map [pending]
- Liệt kê file/module cần thêm hoặc sửa: `app/orchestrator/*`, `app/services/chat.py`, có thể thêm schema/state helpers.
- Xác định helper nào dùng lại từ search/client repositories thay vì query mới.
- Ghi rủi ro tenant isolation, ownership, và trace metadata.
- Result expected: implementation checklist chi tiết theo file.

### Phase 4 — Verification plan [pending]
- Định nghĩa test/smoke checks cho orchestration flow.
- Xác nhận cách kiểm tra context loading, response composition, và persist message/trace.
- Ghi rõ tiêu chí hoàn thành cho TASK 6.2.
- Result expected: plan kiểm chứng sẵn sàng cho implementation.

## Decisions log

- `app/orchestrator/chat.py` là entry point chính của agent, giống pattern `LegalAgent` trong code mẫu: nó giữ LLM, checkpointer, và process_message.
- `app/services/chat.py` không chứa graph logic; nó chỉ điều phối use case, tạo session/message, và gọi orchestrator.
- `app/orchestrator/graphs/chat_graph.py` giữ workflow LangGraph, còn `state/` và `nodes/` giữ state + bước xử lý.
- Search/listing context nên đi qua service/repository hiện có để giữ tenant scope tập trung.
- Client context nên được đóng gói thành helper riêng thay vì để router ghép dữ liệu thủ công.
- Memory/prompt registry sẽ là việc của task 6.3 và 6.4; task 6.2 chỉ cần chừa contract đủ mở.

## Risks / unknowns

- Chưa có `app/orchestrator/` nên cần chốt cấu trúc tối thiểu trước khi code để tránh tạo file rời rạc.
- Chưa rõ mức độ mock/barebones của response composer trong MVP: có thể là draft response hoặc integration thật với provider.
- Nếu retrieval source tăng thêm ngoài search/client, cần giữ state contract đủ linh hoạt nhưng không quá rộng.
- Cần xác nhận có nên persist trace meta vào `chat_messages.meta_data` ngay ở task 6.2 hay chờ task 6.5.

## Decisions log

- Use `ListingDatabaseService` as the primary source for listings search results.
- Keep search router thin; do not move data-access logic into the router.
- Prefer a small read-model/DTO for search results so Epic 6 can reuse it.
- Ensure soft-delete and tenant scope stay enforced in repository/service layer.
- Epic 4 and Epic 5 do not require additional code changes right now.

## Risks / unknowns

- Some future search use cases may need enrichment from `ClientDatabaseService`, but Epic 5 should not broaden scope prematurely.
- If ranking or multi-source retrieval is added later, the current `list_by_tenant(...)` contract may need an additional abstraction layer.
- For current Epic 4/5 MVP, none of the above blocks completion.
