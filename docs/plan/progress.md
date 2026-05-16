# Tiến độ

## Session 1

- Đã tạo bộ planning-with-files bằng tiếng Việt trong `docs/plan/`
- Đã chuyển nội dung HLR sang dạng markdown đọc được
- Đã chuẩn hóa lại bố cục `docs/Realtor_AI_HLR.md`
- Đã cập nhật `findings.md` với đánh giá sơ bộ

## Session 2

- Đã đọc lại file HLR sau khi người dùng đổi định dạng
- Đã xác định tài liệu có thể đọc và phân tích được
- Đã ghi nhận rằng tài liệu có xu hướng đưa quá nhiều giải pháp kỹ thuật ngay ở HLR

## Session 3

- Đã rút gọn HLR thành bản MVP clean hơn tại `docs/Realtor_AI_HLR_MVP.md`
- Đã bổ sung danh sách chức năng chính kèm ý tưởng triển khai cho từng chức năng
- Đã chuẩn bị kế hoạch tiếp theo cho database, ERD và các diagram phân tích

## Session 4

- Đã chốt schema MVP cuối cùng vào `docs/database/schema.sql`
- Đã thêm seed data mẫu để dễ vẽ bảng và thử query
- Đã thêm README mô tả phạm vi schema tại `docs/database/README.md`
- Đã bổ sung các thành phần còn thiếu: `user_sessions`, `daily_stats`, `import_jobs`, `search_queries.session_id`, `agent_memories`, `view_count`

## Session 5

- Đã rà lại `docs/Realtor_AI_HLR_MVP.md` và `docs/plan/` theo yêu cầu xác định sơ đồ còn thiếu
- Đã bổ sung danh sách sơ đồ cần vẽ còn thiếu vào `findings.md`
- Cần dùng danh sách này để chốt phạm vi diagram trước khi sang bước vẽ chi tiết

## Session 6

- Đã tạo file draw.io import được cho use case diagram tại `docs/diagram/use_case_diagram/realtor_ai_usecase.drawio`
- Đã phân màu khác nhau cho 3 nhóm user: Broker, Tenant Admin, Super Admin
- Đã cập nhật `findings.md` để ghi nhận file sơ đồ đã tạo

## Session 7

- Đã lên plan chi tiết để tách use case diagram theo từng module
- Đã bổ sung yêu cầu rõ ràng về `<<include>>` và `<<extend>>` trong `task_plan.md`
- Đã ghi nhận rằng nên tách diagram theo module để dễ đọc và đúng phạm vi MVP
- Đã bắt đầu soạn các file diagram riêng cho từng module
- Đã tạo các file: `search_module_usecase.drawio`, `crm_module_usecase.drawio`, `listing_module_usecase.drawio`, `booking_module_usecase.drawio`, `chat_memory_module_usecase.drawio`, `tenant_module_usecase.drawio`

## Session 8

- Đã vẽ lại các use case module theo style UML chuyên nghiệp, gần với bố cục ảnh mẫu người dùng cung cấp
- Đã chuẩn hóa system boundary, actor, oval use case, và đường `<<include>>` / `<<extend>>`
- Cần bổ sung thêm module `admin_permission_module_usecase.drawio` nếu tiếp tục hoàn thiện bộ diagram chi tiết

## Session 9

- Đã lấy `booking_module_usecase.drawio` làm chuẩn XML cho Draw.io
- Đã sửa lại toàn bộ file use case module trong `docs/diagram/use_case_diagram/` theo chuẩn: actor-solid line, include/extend là edge có label trực tiếp
- Đã bỏ mô hình label text rời, chuyển hoàn toàn sang value của edge để ổn định khi kéo thả trong Draw.io
- Các file đã đồng bộ lại: `booking_module_usecase.drawio`, `search_module_usecase.drawio`, `crm_module_usecase.drawio`, `listing_module_usecase.drawio`, `chat_memory_module_usecase.drawio`, `tenant_module_usecase.drawio`

## Session 10

- Đã sửa lại `listing_module_usecase.drawio` theo đúng style chuẩn UML của bộ diagram
- Đã thêm mới `admin_permission_module_usecase.drawio` cho nhóm quản trị phân quyền
- Đã giữ bộ diagram use case theo cùng một layout thống nhất để dễ import và chỉnh trong Draw.io

## Session 11

- Đã tiếp tục theo hướng `planning-with-files`: đọc lại `task_plan.md`, `findings.md`, `progress.md` trước khi làm.
- Đã đối chiếu `docs/Realtor_AI_HLR_MVP.md` để chọn các luồng chính cần ưu tiên cho activity diagram.
- Đã dùng `docs/diagram/activity_diagram/demo2.drawio` làm chuẩn style và tạo thêm các file:
  - `docs/diagram/activity_diagram/crm_client_activity.drawio`
  - `docs/diagram/activity_diagram/listing_share_activity.drawio`
  - `docs/diagram/activity_diagram/booking_activity.drawio`
  - `docs/diagram/activity_diagram/chat_context_activity.drawio`
  - `docs/diagram/activity_diagram/tenant_user_admin_activity.drawio`
- Các sơ đồ đã có decision node, branch lỗi, và phân tách swimlane rõ để hỗ trợ đọc flow và bám code khi triển khai.

## Session 12

- Đã cập nhật `docs/Realtor_AI_HLR_MVP.md` theo scope MVP mới: single-tenant (một sàn duy nhất).
- Đã loại khỏi tài liệu MVP các phần liên quan Booking và Multi-tenant.
- Đã đồng bộ ghi chú phạm vi mới vào `docs/plan/task_plan.md` và `docs/plan/findings.md`.

## Session 13

- Đã đọc lại `docs/` và `docs/Realtor_AI_HLR_MVP.md` để chuẩn hóa lại toàn bộ chức năng theo module.
- Đã tạo file inventory API / chức năng tại `docs/plan/api_inventory.md`.
- File mới bao phủ các module: auth, user, permission, tenant, listing, CRM, search, chat/memory, analytics, activity log, sync/job, file upload, system health.
- Đã giữ inventory ở trạng thái gọn hơn và loại bỏ `booking` + `price-insight` theo yêu cầu mới.

## Session 14

- Đã chuẩn hoá lại `docs/plan/api_inventory.md` theo hướng code-friendly, sát nguyên tắc `/karpathy-guidelines`.
- Cấu trúc mới chia rõ `MVP` và `Later`, ưu tiên CRUD trước rồi mới đến action route.
- Đã loại bỏ toàn bộ module/API liên quan `booking` và `price-insight` khỏi inventory.
- Đã thêm phần coding rules để dùng trực tiếp khi implement backend/frontend.

## Session 15

- Đã cập nhật `docs/plan/task_plan.md` để phản ánh hướng kiến trúc FastAPI native style + dependency injection cho Realtor AI Copilot.
- Đã bổ sung Phase 5 cho việc chuẩn hóa cấu trúc dự án theo `api/`, `services/`, `orchestrator/`, `repositories/`, `policies/`, `infrastructure/`.
- Đã ghi rõ mục tiêu làm sáng tỏ flow `/chat`, `/search`, `/clients`, `/listings` để phục vụ triển khai thực tế.
- Đã giữ `docs/plan/` làm nơi theo dõi tiến độ và kế hoạch triển khai dự án.

## Session 16

### Đánh giá cấu trúc dự án

- Đọc và đánh giá toàn diện cấu trúc thực tế vs `fastapi_llm_project_structure_plan.md` và `schema.sql`.
- Phát hiện và ghi nhận vào artifact: `repositories/models.py` sai vị trí, `api/docs/` là OpenAPI helpers (không phải log), `jwt_secret_key` hardcode.
- Xác định pattern `database_service.py` là DAO intentional — chỉ cần tách nhỏ hơn theo domain.

### Refactor cấu trúc code (Phase 6)

- **Tạo `app/models/`** — tách từ `repositories/models.py`, chia thành 8 file domain:
  - `user.py`: Tenant, Role, User, UserSession, Permission, RolePermission
  - `policy.py`: Policy
  - `listing.py`: Listing, ImportJob
  - `client.py`: Client, ClientListing
  - `chat.py`: ChatSession, ChatMessage
  - `search.py`: SearchQuery, SearchFeedback
  - `audit.py`: AuditLog, ActivityLog
  - `analytics.py`: DailyStats, SyncJob
- **19/19 bảng** trong `schema.sql` đã có ORM model (trước chỉ có 6/19).
- **Merge `api/docs/`** → gộp `common.py` và `security.py` vào `core/openapi.py`, xóa folder `api/docs/`.
- **Xóa `repositories/models.py`** — file cũ đã bị thay thế hoàn toàn bởi `app/models/`.
- **Update imports** ở 4 files bị ảnh hưởng: `api/deps.py`, `api/routers/auth.py`, `repositories/database_service.py`, `seeds/initial.py`.
- **Fix `jwt_secret_key`** — bỏ default hardcode `"bancutewa10304"`, dùng `Field(...)` để bắt buộc từ `.env`.
- **Sửa lỗi SQLAlchemy** — đổi tên column `metadata` → `meta_json` trong `ChatMessage` và `ActivityLog` (reserved word).
- **Verify**: `from app.models import ... 19 models` → OK; `from app.main import app` → OK.

## Session 17

### Hoàn thiện tách DAO (Phase 7)

- Đã tách hoàn toàn `app/repositories/database_service.py` (monolithic DAO) thành 8 class repositories riêng biệt tương ứng với từng domain:
  - `UserDatabaseService`, `SessionDatabaseService`, `PermissionDatabaseService`, `ListingDatabaseService`, `ClientDatabaseService`, `ChatDatabaseService`, `SearchDatabaseService`, `AuditDatabaseService`, `AnalyticsDatabaseService`.
- Đã update dependency injection trong `app/api/deps.py` để sử dụng các repository nhỏ giọt (e.g. `UserDbDep`, `SessionDbDep`) thay vì `AuthDbDep`.
- Đã refactor `AuthService` và `auth_router` để sử dụng các DAO mới một cách chính xác.
- Xoá hoàn toàn file `database_service.py` cũ và kiểm tra ứng dụng khởi động thành công mà không gặp lỗi module.

## Session 18

### Rà soát TASK 2.1 và cập nhật planning files

- Đối chiếu lại toàn bộ TASK 2.1 / 2.1A / 2.1B theo `docs/jira/realtor_ai_epic2_detailed_plan.md`.
- Xác nhận code hiện tại đã có login, refresh, logout, me, forgot password, reset password, reset token store, và mail service.
- Ghi nhận một điểm còn cần chốt: `reset_password_base_url` nên lấy từ `.env`/config chính thức thay vì hardcode nếu frontend đã có URL thật.
- Cập nhật `docs/plan/task_plan.md`, `docs/plan/findings.md` để phản ánh trạng thái hiện tại và các điểm còn open.

## Session 19

### Research cho TASK 2.2

- Đọc `docs/jira/realtor_ai_2_week_jira_plan.md` và `docs/jira/realtor_ai_epic2_detailed_plan.md` để chốt scope TASK 2.2.
- Quét nhanh toàn bộ `app/` để xác định các điểm đã có sẵn cho RBAC/PBAC và tenant isolation.
- Ghi nhận rằng code đã có `Permission`/`RolePermission`/`PermissionDatabaseService`, nhưng chưa có policy layer riêng trong `app/policies/`.
- Ghi nhận `TenantIdDep` vẫn là placeholder và sẽ là một phần việc chính nếu tiếp tục triển khai TASK 2.2.

## Session 20

### Tạo file hướng dẫn đọc tài liệu cho task trong `docs/jira/`

- Tạo mới `docs/plan/docs_guide.md` làm bản đồ đọc tài liệu trước khi làm task.
- File này chỉ rõ nên đọc file nào để hiểu cấu trúc dự án, database, auth/policy/tenant, và các module nghiệp vụ.
- Mục tiêu là mỗi khi nhận task ở `@docs/jira/`, có ngay một checklist tài liệu chuẩn để vào việc nhanh và đúng ngữ cảnh.

## Session 21

### Bắt đầu triển khai TASK 2.2 RBAC/PBAC

- Đọc lại `docs/plan/docs_guide.md` và `docs/jira/realtor_ai_epic2_detailed_plan.md` trước khi sửa code.
- Tạo lớp policy helper dùng lại trong `app/policies/access.py`.
- Tạo repository đọc `policies` tại `app/repositories/policy_repository.py`.
- Tạo dependency guard `permission_guard()` trong `app/api/dependencies/permissions.py`.
- Gắn một endpoint demo `/auth/me/permission-check` để có check end-to-end ban đầu.
- Chạy lint và đã sửa xong các lỗi cSpell liên quan đến thuật ngữ PBAC.

## Session 22

### Tiếp tục triển khai TASK 2.2

- Bổ sung `TenantIdDep` thực thi thật trong `app/api/dependencies/tenant.py` để resolve tenant từ current user.
- Chuẩn hóa `app/policies/access.py` với `permission_code()` và `RESOURCE_ACTIONS` để mapping quyền rõ hơn.
- Duy trì guard demo `/auth/me/permission-check` như một điểm test end-to-end cho RBAC/PBAC.
- Chạy lint lại cho các file policy/dependency/router và không phát sinh lỗi mới.

## Session 23

### Hoàn thiện TASK 2.2 và đánh dấu checklist

- Chốt danh sách role/permission MVP trong `app/policies/access.py` và bổ sung helper quyền theo resource.
- Thêm ownership hook tối thiểu `can_access_own_resource()` để sẵn sàng cho case ownership check.
- Chuẩn hóa response 401/403 ở endpoint demo bằng `COMMON_ERROR_RESPONSES` và `api_error_response`.
- Thêm route `/auth/me/owner-check` để có mẫu kiểm tra ownership end-to-end.
- Cập nhật checklist TASK 2.2 trong `docs/jira/realtor_ai_epic2_detailed_plan.md` sang trạng thái done.

## Session 24

### Chốt TASK 2.2 và viết file tổng hợp dễ đọc

- Xác nhận TASK 2.2 đã hoàn thiện theo MVP.
- Tạo `docs/plan/task_2_2_summary.md` để giải thích code theo từng file và flow chạy end-to-end.
- File summary được viết theo kiểu dễ đọc để mở lên là hiểu ngay code nào làm gì, router gọi gì, policy chạy ra sao.

## Session 25

### Rà lại TASK 2.2 theo hướng Karpathy-guidelines và viết lại docs

- Rà lại `app/policies/access.py` để rút policy về đúng mức tối thiểu, không thêm abstraction thừa.
- Viết lại `docs/plan/task_2_2_summary.md` theo hướng giải thích flow thật dễ đọc cho lần mở lại sau này.
- Tài liệu mới tập trung vào luồng auth → tenant → policy → router thay vì liệt kê quá nhiều chi tiết kỹ thuật.

## Session 25

### Rà soát lại TASK 2.2 theo karpathy-guidelines

- Đọc skill `karpathy-guidelines` để kiểm tra lại mức độ tối giản của policy layer.
- Nhận thấy `RESOURCE_ACTIONS` là abstraction thừa nên đã loại bỏ khỏi `app/policies/access.py`.
- Rút gọn summary tài liệu để phản ánh đúng hướng MVP: role map + permission code + evaluate policy + tenant check + ownership hook.
- Giữ lại các phần thật sự cần cho flow: permission guard, tenant dep, seed, router demo.

## Session 23

### Hoàn thiện phần 2 của TASK 2.2

- Mở rộng policy helper thành bộ hàm theo resource: listing, client, search, chat, policy.
- Bổ sung `RESOURCE_GUARD_MAP` để các router có thể tạo guard theo resource/action một cách thống nhất.
- Thêm các router placeholder có guard thật cho `listings`, `clients`, `search`, `chat` và gắn vào `api_router`.
- Chuẩn hóa seed RBAC bằng cách mở rộng permission list và role-permission mapping cho `SUPER_ADMIN`, `TENANT_ADMIN`, `BROKER`.
- Chạy lint lại, còn warnings cSpell trong seed file nhưng không có lỗi Python/logic mới.

## Session 23

### Phần 2 của TASK 2.2

- Mở rộng policy helpers cho từng resource: `listing`, `client`, `search`, `chat`, `policy`.
- Tạo router placeholder có guard cho `listings`, `clients`, `search`, `chat` để map quyền end-to-end.
- Gắn các router mới vào `app/api/api.py` để application có thể expose đầy đủ các guard demo.
- Cập nhật `docs/plan/findings.md` để ghi nhận phạm vi RBAC/PBAC đã được chuẩn hóa thêm một bước.

## Session 24

### Update RBAC

- Bắt đầu cập nhật lại tài liệu plan dựa trên `docs/database`, `docs/architecture`, và `docs/Realtor_AI_HLR_MVP.md`.
- Đã đọc và chốt hướng mới: **RBAC-only**, không dùng PBAC trong MVP.
- Đã rà soát schema database hiện tại để xác định phần auth/authorization, tenant isolation, listings, clients, chat, search, audit, stats, jobs.
- Đã ghi nhận findings ban đầu vào `docs/plan/findings.md`.
- Đã cập nhật `docs/plan/task_plan.md` để phản ánh phạm vi RBAC-only và tenant isolation.
- Đã cập nhật `docs/plan/api_inventory.md` để thay mục PBAC bằng tenant isolation + RBAC guard.
- Tiếp theo: rà lại toàn bộ `docs/plan/api_inventory.md` nếu cần tinh chỉnh endpoint/role theo schema mới.

## Session 25

### Đánh dấu hoàn tất Epic 2

- Đối chiếu lại `docs/jira/realtor_ai_epic2_detailed_plan.md` với code hiện tại và xác nhận Epic 2 đã hoàn tất theo phạm vi MVP.
- Cập nhật `docs/jira/realtor_ai_epic2_detailed_plan.md` để đánh dấu `TASK 2.4` hoàn tất và thêm ghi chú seed dữ liệu test cho listing/client/chat/search.
- Dùng `planning-with-files` để cập nhật lại `docs/plan/task_plan.md`, `docs/plan/findings.md`, và `docs/plan/progress.md` theo trạng thái mới.
- Đánh dấu `Phase 8` trong `task_plan.md` là hoàn tất vì research RBAC/tenant/auth cho TASK 2.2 đã xong và không cần tiếp tục ở nhánh này.
- Ghi nhận rằng Epic 2 hiện đã đủ nền cho các module phía sau: auth, RBAC, tenant isolation, seed dev.

## Session 26

### Bắt đầu TASK 3.2 — CRUD listings

- Chốt hướng xử lý: `DELETE /listings/{id}` sẽ là soft delete.
- Chốt ownership rule cho thao tác sửa/xóa là `created_by`.
- Đọc lại model/repository/service/listing router hiện tại và bắt đầu code theo plan đã lên.
- Cập nhật `app/schemas/listing.py` để có `ListingListResponse` và validation tốt hơn cho giá/diện tích.
- Nâng `app/repositories/listing_repository.py` để trả về cả items và total cho list endpoint.
- Viết lại `app/services/listing.py` để giữ business logic ở service, áp dụng tenant scope và ownership check theo `created_by`.
- Thay router placeholder bằng CRUD thật trong `app/api/routers/listing.py`, vẫn giữ guard auth/RBAC/tenant.
- Chạy lint sau khi sửa và còn một cảnh báo linter chưa rõ nguyên nhân trong repository cần rà lại nếu tiếp tục.

## Session 26

### Bắt đầu plan cho TASK 3.2

- Đọc `docs/jira/realtor_ai_epic3_detailed_plan.md` và `docs/plan/docs_guide.md` để chốt scope TASK 3.2.
- Đối chiếu lại `docs/plan/task_plan.md`, `docs/plan/findings.md`, `docs/plan/api_inventory.md` cùng các file listing liên quan.
- Ghi nhận contract hiện tại của `Listing` ORM và `ListingDatabaseService` đã sẵn sàng cho CRUD API.
- Xác định cần ưu tiên giữ router mỏng, bám service/repository, và chốt rõ soft delete vs status-driven trước khi code.

## Session 27

### Hoàn tất TASK 3.2 — CRUD listings

- Bổ sung `PATCH /listings/{id}/status` để hoàn chỉnh bộ CRUD theo checklist Epic 3.
- Tách lỗi nghiệp vụ của listing ra thành exception riêng trong `app/security/exceptions.py` để router/service không phải dùng `HTTPException` trực tiếp cho các case domain chính.
- Chuẩn hóa validation status cho create/update/list/status update trong `ListingService`.
- Dọn lại router listings để chỉ còn wiring + dependency, không ôm business logic.
- Chạy lint lại cho các file liên quan và đã sạch lỗi.
- Cập nhật checklist TASK 3.2 trong `docs/jira/realtor_ai_epic3_detailed_plan.md` sang done.

## Session 28

### Sửa status listing khớp HLR MVP

- Đối chiếu lại `docs/database/schema.sql` và `docs/Realtor_AI_HLR_MVP.md`.
- Phát hiện status listing trong code đang lệch so với MVP (code dùng `paused`/`archived`, HLR dùng `inactive`/`rented`).
- Sửa `ListingService.ALLOWED_STATUSES` về đúng bộ status của MVP: `draft`, `active`, `inactive`, `sold`, `rented`.
- Ghi nhận update này vào `docs/plan/findings.md` để tránh lệch contract ở các task sau.
