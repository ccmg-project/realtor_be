# Jira Plan chi tiết — Epic 6: Chat orchestration, memory & prompt registry

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 6, theo hướng đủ chi tiết để team có thể bắt đầu triển khai chat orchestration ngay, đồng thời đã rà lại để khớp chặt hơn với schema và code hiện tại trong repo.

**Nguồn tham chiếu chính:**

- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/jira/realtor_ai_epic5_detailed_plan.md`
- `docs/jira/realtor_ai_epic4_detailed_plan.md`
- `docs/database/schema.sql`
- `app/models/chat.py`
- `app/models/search.py`
- `app/models/client.py`
- `app/models/listing.py`
- `app/repositories/chat_repository.py`
- `app/repositories/search_repository.py`
- `app/repositories/client_repository.py`
- `app/repositories/listing_repository.py`
- `app/api/routers/chat.py`
- `app/security/tenant.py`
- `app/security/rbac.py`
- `app/api/dependencies/rbac.py`
- `app/api/dependencies/tenant.py`
- `app/services/search.py`

**Nguyên tắc cho Epic 6:**

- Chỉ tập trung vào chat orchestration cho MVP, không mở rộng sang agent framework phức tạp, multi-tool autonomy, hay memory graph nâng cao.
- Chat phải tái sử dụng các contract đã có từ Epic 4 và Epic 5: `clients`, `listings`, `search_queries`, `search_feedback`.
- Router mỏng, business logic nằm ở service/orchestrator layer, truy cập dữ liệu đi qua repository.
- Bắt buộc tôn trọng auth, RBAC và tenant isolation đã có ở Epic 2.
- Dùng đúng các bảng / model hiện có trong repo: `chat_sessions`, `chat_messages`, `search_queries`, `clients`, `listings`.
- Memory ngắn hạn nên ưu tiên cơ chế summary + context JSON của `ChatSession`.
- Mem0 là lớp long-term memory chính của Epic 6, dùng để lưu trí nhớ dài hạn theo `session_id` + `client_id`.
- Prompt registry phải có versioning và trace được, nhưng chưa cần hạ tầng template engine phức tạp.
- LangGraph entrypoint phải đóng vai trò agent/orchestrator facade giống `LegalAgent` trong code mẫu; graph/node/state chỉ giữ workflow.
- Context manager cần hỗ trợ history window, token budget, truncation, summarize memory, và packing context để prompt không phình quá mức.
- Cần có retry handler ở orchestrator boundary để bảo vệ LLM calls khi provider lỗi tạm thời.
- Cần có model router và provider abstraction ngay từ đầu để Gemini là provider mặc định nhưng vẫn swap được sau này.
- Tránh over-engineering: chỉ giữ đủ cấu trúc để chat trả lời đúng ngữ cảnh, dễ debug, và có thể mở rộng sang automation sau này.

**Checklist tổng Epic 6:**

- [x] TASK 6.1 — Tạo chat service và chat session lifecycle
- [x] TASK 6.2 — Implement orchestrator graph cho chat
- [x] TASK 6.3 — Thiết kế memory summary và long-term memory flow
- [x] TASK 6.4 — Thiết lập prompt registry và versioning
- [x] TASK 6.5 — Ghi audit/telemetry cho chat requests

---

## Epic 6 — Chat orchestration, memory & prompt registry

### Epic goal

Triển khai luồng chat cho MVP để broker có thể trò chuyện với hệ thống trong đúng ngữ cảnh tenant, client, listing và search. Epic này phải xây dựng được một lớp orchestration đủ rõ để sau này mở rộng sang retrieval, memory, prompt versioning, audit, và tool calling mà không phải viết lại từ đầu.

### Definition of done

Epic 6 được xem là hoàn tất khi:

- Có chat session lifecycle rõ ràng, bám theo `chat_sessions` và `chat_messages`.
- Có service/orchestrator layer tách biệt khỏi router.
- Có cơ chế tạo session, lưu message, đọc lịch sử, và cập nhật summary tối thiểu.
- Có memory flow dựa trên `summary_text` và `context_json` của `ChatSession`.
- Có prompt registry theo version, không hardcode prompt trong router/service.
- Có ghi nhận metadata đủ dùng để debug prompt, model, latency, và trace theo session.
- Chat luôn scope theo tenant, không lộ dữ liệu cross-tenant.
- Chat có thể tái sử dụng search context từ Epic 5 và client context từ Epic 4.
- Có contract rõ để sau này gắn LLM / retrieval / tool calling mà không phá kiến trúc hiện tại.

---

## TASK 6.1 — Tạo chat service và chat session lifecycle

### Mục tiêu

Xây dựng lớp service cho chat để quản lý vòng đời session, lưu message, và chuẩn hóa cách truy xuất lịch sử chat theo tenant / broker / client.

### Rà soát hiện trạng repo trước khi triển khai

- `app/models/chat.py` đã có sẵn 2 ORM model:
  - `ChatSession`
  - `ChatMessage`
- `ChatSession` hiện có các field phù hợp cho MVP:
  - `tenant_id`
  - `broker_user_id`
  - `client_id`
  - `title`
  - `status`
  - `summary_text`
  - `context_json`
  - `created_at`
  - `updated_at`
- `ChatMessage` hiện có các field phù hợp cho MVP:
  - `session_id`
  - `sender_type`
  - `sender_user_id`
  - `message_type`
  - `content`
  - `meta_data`
  - `created_at`
- `app/repositories/chat_repository.py` hiện đã có `ChatDatabaseService` với các method nền:
  - `find_session_by_id(...)`
  - `find_active_session(...)`
  - `list_sessions_by_broker(...)`
  - `get_recent_messages(...)`
  - `count_messages_since_summary(...)`
  - `update_summary(...)`
- `app/api/routers/chat.py` hiện chỉ là placeholder trả message theo permission guard.

### Phạm vi công việc

- Xác định contract service cho chat session:
  - create session
  - load session by id
  - list sessions by broker
  - append message
  - close / archive session nếu cần
- Chuẩn hóa lifecycle session cho MVP:
  - session active mặc định khi tạo
  - session có thể gắn `client_id` nếu chat đi theo khách hàng cụ thể
  - session có thể lưu `context_json` để giữ metadata ngữ cảnh
- Thiết kế message persistence:
  - lưu message user
  - lưu message assistant
  - lưu message hệ thống nếu cần
  - giữ `meta_data` để lưu token usage, source, model, tool trace
- Chuẩn hóa output contract cho session/message:
  - session summary
  - recent messages
  - metadata context
- Chốt rule tenant / ownership:
  - broker chỉ xem session của chính mình trong tenant
  - tenant admin hoặc super admin có thể có quyền rộng hơn nếu policy cho phép
  - mọi query phải scope theo tenant
- Chuẩn bị helper để chat service có thể lấy context từ:
  - client summary từ Epic 4
  - search context từ Epic 5
  - listing detail / history khi cần

### Output mong đợi

- Có chat repository/service rõ ràng, dễ test.
- Có contract session/message ổn định.
- Có thể tạo và đọc session theo tenant/broker.
- Có nền để orchestrator layer ở TASK 6.2 dùng lại.

### Acceptance criteria

- Tạo session chat thành công với tenant và broker hợp lệ.
- Có thể thêm message vào session và đọc lại đúng thứ tự.
- Session list không lộ dữ liệu ngoài tenant hoặc ngoài quyền truy cập.
- Service không chứa SQL/ORM lẫn lộn với router.
- `summary_text` và `context_json` được coi là nguồn chuẩn cho session state nhẹ.

### Checklist theo dõi

- [x] Rà soát schema/model chat và đối chiếu `schema.sql`
- [x] Xác định field bắt buộc cho session/message MVP
- [x] Implement service create/load/list session
- [x] Implement append message và read recent messages
- [x] Chuẩn hóa mapping model -> response schema
- [x] Gắn tenant scope và ownership rule cho session access
- [x] Chuẩn bị contract để search/client context inject vào session

### Trạng thái

- TASK 6.1: hoàn tất

### Implementation notes

- Ưu tiên logic rõ ràng, dễ đọc hơn là abstraction quá sâu.
- Router chỉ nên gọi service, không xử lý persistence trực tiếp.
- Nếu cần helper chung cho scope tenant, tái sử dụng helper từ Epic 2.
- Không nên tách riêng message stream / websocket trong Epic 6 MVP nếu chưa có nhu cầu rõ.

### Dependencies

- Skeleton project từ Epic 1
- Auth, RBAC và tenant isolation từ Epic 2
- Clients contract từ Epic 4
- Search contract từ Epic 5
- `app/models/chat.py`
- `app/repositories/chat_repository.py`

---

## TASK 6.2 — Implement LangGraph-based orchestrator graph cho chat

### Mục tiêu

Tách logic điều phối chat thành một orchestrator/service layer riêng để quản lý flow: nhận input, load context, chọn nguồn tri thức, tạo response, và lưu kết quả.

### Phạm vi công việc

- Thiết kế chat orchestration flow tối thiểu cho MVP:
  - nhận input từ user
  - load session history
  - load client context nếu session gắn `client_id`
  - load search / listing context nếu câu hỏi cần tìm kiếm
  - tạo response draft
  - lưu message và metadata
- Chọn cấu trúc orchestration dựa trên LangGraph để giữ flow rõ ràng nhưng vẫn mở rộng được:
  - graph skeleton nội bộ theo StateGraph
  - node tách rõ session/context/LLM/trace
  - service chỉ đóng vai trò gọi graph và persist kết quả
- Chốt input/output state cho orchestrator:
  - `session_id`
  - `tenant_id`
  - `broker_user_id`
  - `client_id`
  - `message_text`
  - `history`
  - `session_context`
  - `client_context`
  - `search_context`
  - `retrieved_context`
  - `response_text`
  - `trace_meta`
- Chuẩn hóa các node/hook cơ bản:
  - session loader
  - context assembler
  - context manager (history window / truncation / packing)
  - prompt manager
  - model router / provider layer
  - retry handler cho LLM call
  - response composer
  - trace builder
  - persistence step
- Xác định contract để sau này có thể cắm LLM provider hoặc tool layer vào mà không sửa router.
- Không đưa prompt chi tiết hoặc registry logic vào router; orchestrator facade và graph mới là nơi duy nhất điều phối.

### Rà soát hiện trạng repo trước khi triển khai

- `app/api/routers/chat.py` hiện mới là placeholder, nên TASK 6.2 cần thay bằng flow thật.
- `app/services/search.py` đã có thể dùng làm nguồn retrieval cho listings trong chat.
- `app/repositories/client_repository.py` và `app/repositories/listing_repository.py` là nguồn dữ liệu domain cho context.
- `app/models/chat.py` đã đủ field để lưu session state nhẹ qua `summary_text` và `context_json`.
- `app/core/config.py` cần được cập nhật để đọc `llm_provider`, `llm_model`, API keys, retry settings, và base URL từ env theo kiểu code mẫu settings.

### Output mong đợi

- Có orchestrator skeleton rõ ràng.
- Có luồng chat end-to-end ở mức MVP.
- Có điểm nối rõ giữa chat, search, và client context.
- Có thể thay đổi LLM/provider sau này mà không thay router.

### Acceptance criteria

- Một input chat có thể đi qua orchestrator và sinh response có ngữ cảnh.
- Orchestrator có thể dùng lại search/service data theo tenant.
- Không cần viết lại session/message persistence khi đổi prompt hoặc model.
- State đầu vào/đầu ra của orchestrator được mô tả rõ và test được.

### Checklist theo dõi

- [x] Chốt cấu trúc orchestrator cho MVP
- [x] Implement context loading từ session/client/search source
- [x] Implement response composition pipeline
- [x] Chuẩn hóa trace meta cho từng bước orchestration
- [x] Gắn persistence step để lưu assistant message
- [x] Chuẩn bị contract để thay LLM/provider sau này

### Implementation notes

- Không nên xây agent framework đầy đủ trong Epic 6.
- Nên ưu tiên pipeline rõ ràng hơn graph phức tạp.
- Nếu cần tách node riêng, chỉ nên giữ các node đủ thực dụng cho MVP.
- Retrieval từ Epic 5 nên được xem là một bước trong orchestrator, không phải service cạnh tranh với chat.

### Dependencies

- TASK 6.1
- Epic 4: client context
- Epic 5: search/retrieval context
- `app/services/search.py`
- `app/repositories/chat_repository.py`
- `app/repositories/client_repository.py`
- `app/repositories/listing_repository.py`

---

## TASK 6.3 — Thiết kế memory summary và long-term memory flow

### Mục tiêu

Cài đặt cơ chế summary hội thoại ngắn hạn và long-term memory gắn theo `session_id` + `client_id` để chat giữ được bối cảnh tốt mà không phải nhét toàn bộ lịch sử vào mỗi lần gọi.

### Phạm vi công việc

- Tận dụng đúng schema hiện có của `ChatSession`:
  - `summary_text` cho tóm tắt hội thoại gần đây
  - `context_json` cho checkpoint / metadata / memory nhẹ / state bổ sung
- Xác định long-term memory tối thiểu cho MVP theo scope session:
  - memory gắn với `session_id`
  - memory có thể gắn thêm `client_id` nếu session có khách hàng cụ thể
  - `client_id` có thể `null` cho session không gắn khách hàng
  - Mem0 là store chính cho long-term memory; broker user id không phải key memory chính vì broker chỉ là actor tạo hội thoại
- Thiết kế summary update flow:
  - định kỳ cập nhật summary sau một số message nhất định
  - khi summary được cập nhật, lưu cursor / checkpoint nhỏ gọn trong `context_json`
  - giữ recent messages ngắn gọn để prompt không phình quá mức
- Quy định cách merge memory:
  - summary_text là nguồn chuẩn cho short-term memory
  - `context_json` chỉ giữ checkpoint, flags, và metadata nhỏ
  - memory từ client context và search context được đọc vào lúc render prompt, không nhân bản vào state dài hạn một cách dư thừa
- Chuẩn hóa rule reset/sync:
  - khi session đổi client hoặc đổi ngữ cảnh lớn thì summary có thể reset hoặc refresh
  - khi `client_id` thay đổi hoặc trở thành `null`, long-term memory phải được đánh giá lại theo session mới
- Mem0 là store chính cho long-term memory; `summary_text` vẫn là short-term memory chuẩn của session.

### Rà soát hiện trạng repo trước khi triển khai

- `ChatSession.summary_text` và `ChatSession.context_json` đã đủ làm lớp memory nhẹ cho MVP.
- `ChatDatabaseService.count_messages_since_summary(...)` và `update_summary(...)` đã cho thấy repo đang nghiêng về flow summarize theo chu kỳ.
- Với long-term memory, nên ưu tiên scope theo `session_id` + `client_id` trong contract hiện tại thay vì theo broker user id.
- Epic 6 nên tận dụng các field này thay vì tạo bảng memory mới ngay.

### Output mong đợi

- Có flow summary rõ ràng.
- Có rule gọn cho memory ngắn hạn và dài hạn.
- Session không cần giữ toàn bộ history dài trong prompt.
- Memory flow đủ đơn giản để test và vận hành.

### Acceptance criteria

- Session có thể được summarize và cập nhật `summary_text`.
- Memory state không phá vỡ lịch sử message gốc.
- Chat vẫn hoạt động đúng khi history dài hơn một ngưỡng nào đó.
- Long-term context có thể đọc từ `context_json` mà không cần schema mới.

### Checklist theo dõi

- [x] Chốt rule summary update theo số message hoặc trạng thái session
- [x] Implement helper generate/update summary
- [x] Chuẩn hóa context_json cho long-term memory nhẹ
- [x] Gắn checkpoint/cursor nếu cần cho summarize flow
- [x] Đảm bảo recent messages và summary không trùng lặp quá mức
- [x] Kiểm tra behavior khi session đổi client hoặc đổi ngữ cảnh
- [x] Ghi rõ Mem0 là store chính cho long-term memory theo `session_id` + `client_id`

### Implementation notes

- Ưu tiên độ ổn định hơn là tự động hóa quá mức.
- Không cần memory graph nhiều tầng trong MVP.
- Summary vẫn là lớp short-term memory của session; Mem0 là lớp long-term memory chính.
- Nếu summary fail, session vẫn phải chat tiếp được bằng recent messages.
- `context_json` nên giữ dữ liệu nhỏ, có cấu trúc, và dễ debug.

### Dependencies

- TASK 6.1, 6.2
- `app/models/chat.py`
- `app/repositories/chat_repository.py`
- Context từ Epic 4 và Epic 5

---

## TASK 6.4 — Thiết lập prompt registry và versioning

### Mục tiêu

Tổ chức prompt theo version, không hardcode trong service, và chuẩn bị cơ chế thay prompt có thể trace được khi cần debug hoặc rollback.

### Phạm vi công việc

- Xác định cách lưu prompt registry cho MVP:
  - file-based registry trong repo
  - module prompt constants có version
  - hoặc một lớp registry service mỏng nếu cần
- Chuẩn hóa metadata prompt:
  - `prompt_key`
  - `version`
  - `description`
  - `enabled`
  - `created_at` / `updated_at` nếu có lưu trữ
- Thiết kế cách inject biến vào prompt:
  - tenant / broker context
  - client summary
  - recent messages
  - search context
  - listing context
  - summary_text
- Chốt rule versioning:
  - mỗi thay đổi prompt lớn phải tăng version
  - response / audit phải ghi nhận prompt version đã dùng
  - có thể rollback về version trước nếu prompt mới lỗi
- Đảm bảo prompt structure đủ rõ cho chat orchestrator nhưng không phụ thuộc trực tiếp vào router.

### Rà soát hiện trạng repo trước khi triển khai

- Hiện repo chưa có prompt registry riêng; Epic 6 cần tạo lớp này mới.
- Vì `app/services/search.py` và các repository đã tồn tại, prompt registry nên chỉ nhận context đã chuẩn hóa, không phải query ORM thô.

### Output mong đợi

- Có prompt registry/versioning rõ ràng.
- Prompt không còn hardcode rải rác trong service/router.
- Có trace được prompt version khi debug.
- Có thể thay prompt mà không ảnh hưởng contract bên ngoài.

### Acceptance criteria

- Chat orchestration lấy prompt từ registry thay vì string hardcode.
- Có thể biết prompt version nào đã sinh ra một response.
- Có thể inject context vào prompt theo contract ổn định.
- Thay prompt không làm vỡ endpoint chat.

### Checklist theo dõi

- [x] Chọn hình thức lưu prompt registry phù hợp với MVP
- [x] Định nghĩa prompt key/version metadata
- [x] Implement helper render prompt với context variables
- [x] Gắn prompt version vào trace/meta của chat
- [x] Kiểm tra rollback/disable version khi cần
- [x] Đảm bảo prompt nhận context đã chuẩn hóa từ orchestrator

### Implementation notes

- Không cần template engine quá nặng nếu context ít.
- Nếu prompt chỉ là vài biến cơ bản, module constants có version là đủ.
- Registry nên tách biệt khỏi business logic của chat.
- Versioning phải đủ đơn giản để team vận hành được trong giai đoạn đầu.

### Dependencies

- TASK 6.2, 6.3
- Chat orchestrator layer
- Context từ Epic 4 và Epic 5

---

## TASK 6.5 — Ghi audit/telemetry cho chat requests

### Mục tiêu

Lưu metadata quan trọng của chat để theo dõi chất lượng, debug prompt, và đối chiếu hành vi hệ thống trong giai đoạn triển khai đầu.

### Phạm vi công việc

- Xác định metadata tối thiểu cần ghi:
  - `tenant_id`
  - `broker_user_id`
  - `session_id`
  - `client_id`
  - `prompt_key`
  - `prompt_version`
  - `model_name` nếu có
  - `latency_ms`
  - `input_tokens` / `output_tokens` nếu có
  - `retrieval_sources`
  - `search_query_id` nếu chat tái sử dụng search result
- Quy định nơi ghi telemetry:
  - service/orchestrator layer là nơi phù hợp
  - không ghi trực tiếp ở router
- Xác định cách lưu audit cho MVP:
  - tận dụng `chat_messages.meta_data`
  - tận dụng `ChatSession.context_json`
  - hoặc nếu dự án đã có audit layer chung thì tái sử dụng nó
- Đảm bảo telemetry là best-effort ở các phần phụ, không làm hỏng flow chat chính nếu chỉ ghi log thất bại.
- Chuẩn bị query history tối thiểu cho debug theo session hoặc broker.

### Rà soát hiện trạng repo trước khi triển khai

- `app/models/chat.py` đã có `meta_data` trên `ChatMessage`, đây là nơi hợp lý để lưu trace ngắn gọn.
- `app/models/search.py` đã có `SearchQuery` và `SearchFeedback`, nên chat telemetry có thể tham chiếu `search_query_id` nếu dùng retrieval.
- Nếu cần audit rộng hơn, có thể tái sử dụng layer audit hiện có thay vì tạo domain mới.

### Output mong đợi

- Có telemetry đủ dùng để debug prompt và chat flow.
- Có trace được prompt version và nguồn context.
- Có thể truy vết session history theo tenant/broker.
- Logging phụ không phá vỡ flow chat chính.

### Acceptance criteria

- Một chat request có thể ghi được metadata tối thiểu.
- Có thể tra lại session nào dùng prompt version nào và nguồn context nào.
- Best-effort logging không làm fail request chat chính.
- Telemetry gắn đúng tenant và actor.

### Checklist theo dõi

- [x] Xác định tập metadata tối thiểu cần ghi
- [x] Implement trace meta cho chat request/response
- [x] Gắn prompt version và retrieval source vào message/session metadata
- [x] Chuẩn hóa handling khi logging thất bại
- [x] Kiểm tra history / debug query theo session hoặc broker
- [x] Đảm bảo tenant context được ghi đúng

### Implementation notes

- Ưu tiên dữ liệu đủ dùng để debug hơn là telemetry quá chi tiết.
- Không cần observability platform riêng trong Epic 6.
- Nếu audit layer chung đã ổn, chỉ nên tái sử dụng thay vì tạo mới.
- Dữ liệu trace nên ngắn, có cấu trúc, và không phình `meta_data` quá mức.

### Dependencies

- TASK 6.1, 6.2, 6.4
- `app/models/chat.py`
- `app/repositories/chat_repository.py`
- `app/models/search.py`
- Audit layer nếu đã có trong dự án

---

## Recommended implementation order

### Phase A — Chat foundation

1. TASK 6.1 — Tạo chat service và chat session lifecycle
2. TASK 6.3 — Thiết kế memory summary và long-term memory flow

### Phase B — Orchestration and prompts

3. TASK 6.2 — Implement orchestrator graph cho chat
4. TASK 6.4 — Thiết lập prompt registry và versioning

### Phase C — Traceability

5. TASK 6.5 — Ghi audit/telemetry cho chat requests

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — Chat session & message foundation

**Sub-tasks:**

- Rà soát `chat_sessions` và `chat_messages`
- Implement session lifecycle
- Implement append/read message
- Chuẩn hóa session list theo broker/tenant
- Thêm response schema cho session/message

### Story 2 — Chat orchestration pipeline

**Sub-tasks:**

- Chốt orchestration flow MVP
- Load client/search context vào chat
- Implement response composition
- Lưu assistant response và trace meta
- Tách router khỏi logic orchestration

### Story 3 — Memory & summary

**Sub-tasks:**

- Chốt rule summary update
- Implement `summary_text` update flow
- Chuẩn hóa `context_json` cho long-term memory
- Kiểm tra behavior với history dài
- Đảm bảo session vẫn chat được khi summarize fail

### Story 4 — Prompt registry & telemetry

**Sub-tasks:**

- Thiết kế prompt registry versioned
- Implement prompt render helper
- Ghi prompt version / model / latency vào trace
- Chuẩn hóa audit/telemetry metadata
- Verify debug flow theo session/broker

---

## Suggested technical boundaries for Epic 6

### Nên làm

- Dùng repository/service tách bạch
- Scope tenant ở mọi query
- Tái sử dụng client/search context hiện có
- Ghi summary và trace metadata gọn, có cấu trúc
- Thiết kế prompt versioning đơn giản nhưng rõ ràng

### Không nên làm

- Xây agent framework hoàn chỉnh trong epic này
- Nhét logic orchestration vào router
- Làm memory graph phức tạp hơn nhu cầu MVP
- Tạo thêm bảng mới nếu `summary_text` và `context_json` đã đủ
- Bỏ qua tenant isolation khi đọc chat session/message

---

## Definition of ready cho Epic 7

Epic 7 chỉ nên bắt đầu khi:

- Chat session lifecycle đã hoạt động ổn định
- Orchestrator đã có flow cơ bản và có thể tái sử dụng
- Memory summary / trace metadata đã có contract rõ
- Prompt registry/versioning đã đủ để debug và rollback
- Team có thể mở rộng sang background jobs hoặc các flow sync mà không phải sửa lại kiến trúc chat cốt lõi

---

## Notes for Jira import

Nếu muốn import sang Jira, có thể tách file này thành:

- `Epic`
- `Story`
- `Sub-task`
- `Acceptance Criteria`
- `Dependencies`
- `Implementation notes`

File này đã được viết để bám sát schema/code hiện tại trong repo và đủ gần với format của Epic 4 / Epic 5 để team dùng trực tiếp.
