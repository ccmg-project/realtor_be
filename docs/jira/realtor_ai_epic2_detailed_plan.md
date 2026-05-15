# Jira Plan chi tiết — Epic 2: Authentication, RBAC & tenant isolation

**Mục đích:**
Tài liệu này mở rộng `docs/jira/realtor_ai_2_week_jira_plan.md` cho riêng Epic 2, theo hướng đủ chi tiết để team có thể bắt đầu implement lớp bảo vệ nền tảng ngay, không cần suy diễn thêm về phạm vi.

**Nguồn tham chiếu chính:**

- `docs/jira/realtor_ai_2_week_jira_plan.md`
- `docs/architecture/fastapi_llm_project_structure_plan.md`
- `docs/database/schema.sql`
- `docs/jira/realtor_ai_epic1_detailed_plan.md`

**Nguyên tắc cho Epic 2:**

- Chỉ làm lớp bảo vệ nền tảng cho MVP, chưa đi sâu vào business logic của listings/clients/chat.
- Auth, RBAC, tenant isolation phải thống nhất một flow, không làm rời rạc theo từng module.
- Ưu tiên FastAPI dependency-based security, router mỏng, policy rõ, guard tách biệt.
- Có thể code ngay sau khi hoàn thành epic này.
- Tránh over-engineering: không dựng IAM framework phức tạp nếu chưa có nhu cầu thật.

**Checklist tổng Epic 2:**

- [x] TASK 2.1 — Implement đăng nhập và xác thực người dùng
- [x] TASK 2.1A — Implement quên mật khẩu (forgot password)
- [x] TASK 2.1B — Implement reset mật khẩu qua email
- [ ] TASK 2.2 — Implement RBAC policy layer
- [ ] TASK 2.3 — Bảo vệ tenant isolation cho toàn bộ request
- [x] TASK 2.4 — Chuẩn hóa seed user/role cho môi trường dev

---

## Epic 2 — Authentication, RBAC & tenant isolation

### Epic goal

Thiết lập lớp bảo vệ nền tảng cho toàn bộ hệ thống để mọi module sau này đều đi qua cùng một chuẩn xác thực, phân quyền, và giới hạn dữ liệu theo tenant.

### Definition of done

Epic 2 được xem là hoàn tất khi:

- Hệ thống có flow xác thực người dùng ổn định cho môi trường dev/MVP.
- Có flow quên mật khẩu và reset mật khẩu qua email (Google App/SMTP).
- Có lớp RBAC để kiểm tra quyền theo vai trò và theo hành động.
- Mọi request có tenant context rõ ràng và dữ liệu được scope đúng tenant.
- Có seed data tối thiểu để dev/test các API cần quyền.
- Có thể gắn auth/policy/tenant guard vào các router listing, client, search, chat mà không phải sửa kiến trúc nền.

---

## TASK 2.1 — Implement đăng nhập và xác thực người dùng

### Mục tiêu

Xây dựng flow authentication cho user nội bộ của sàn, ưu tiên đơn giản, dễ test, và sẵn sàng mở rộng sang các flow auth khác về sau.

### Phạm vi công việc

- Xác định chiến lược auth cho MVP:
  - username/password nội bộ, hoặc
  - email/password nội bộ, hoặc
  - cơ chế tương đương đang khớp với schema hiện có
- Thiết kế luồng login cơ bản:
  - nhận credential
  - validate user tồn tại
  - verify password hash
  - tạo token/session
  - trả về thông tin user tối thiểu
- Thiết kế token handling:
  - access token / refresh token
  - thời hạn token
  - cách đọc token từ header
- Tạo dependency xác thực dùng lại được cho router/service:
  - `get_current_user`
  - `get_current_principal` hoặc tương đương
- Chuẩn bị các endpoint/auth helper cần thiết:
  - login
  - logout nếu có session
  - me/profile nếu cần cho frontend/test
- Chuẩn hóa cách xử lý lỗi auth:
  - sai credentials
  - user inactive/disabled
  - token hết hạn
  - token không hợp lệ

### TASK 2.1A — Implement quên mật khẩu (forgot password)

### Mục tiêu

Cho phép user yêu cầu đặt lại mật khẩu bằng email, hệ thống tạo token reset có hạn dùng và gửi link qua email qua Google App/SMTP.

### Phạm vi công việc

- Xây dựng endpoint nhận email để bắt đầu quy trình forgot password.
- Tạo reset token ngắn hạn, dùng một lần.
- Lưu hash token và thời điểm hết hạn vào DB hoặc cơ chế lưu trữ phù hợp.
- Tích hợp gửi email qua Google App/SMTP.
- Trả response an toàn, không tiết lộ email có tồn tại hay không.
- Chuẩn bị email template reset password.

### Output mong đợi

- Có endpoint forgot password chạy được end-to-end.
- Có token reset mật khẩu có thời hạn.
- Có email gửi link reset qua Google App/SMTP.

### Acceptance criteria

- [x] User nhập email hợp lệ nhận được email reset nếu tài khoản tồn tại.
- [x] Response không lộ việc email có tồn tại hay không.
- [x] Reset token hết hạn hoặc đã dùng thì không hợp lệ.
- [x] Logic gửi mail tách khỏi router.

### TASK 2.1B — Implement reset mật khẩu qua email

### Mục tiêu

Cho phép user đặt lại mật khẩu bằng token reset hợp lệ, đồng thời vô hiệu hóa token cũ và các phiên đăng nhập liên quan nếu cần.

### Phạm vi công việc

- Xây dựng endpoint nhận token reset + mật khẩu mới.
- Verify token còn hạn và chưa bị dùng.
- Hash password mới và cập nhật vào user record.
- Vô hiệu hóa token reset sau khi sử dụng.
- Nếu cần, revoke các session/refresh token cũ của user.
- Chuẩn hóa lỗi khi token sai, hết hạn, hoặc password không hợp lệ.

### Output mong đợi

- Có endpoint reset password chạy được end-to-end.
- Password được cập nhật an toàn.
- Token reset không dùng lại được.

### Acceptance criteria

- [x] User dùng link/token hợp lệ có thể đặt lại mật khẩu.
- [x] Token sai hoặc hết hạn bị chặn đúng cách.
- [x] Mật khẩu cũ không còn dùng để login sau khi reset.
- [x] Session cũ được xử lý theo rule bảo mật đã thống nhất.

### Output mong đợi

- Có flow login chạy được end-to-end
- Có dependency lấy current user từ request
- Có lớp xử lý auth rõ ràng, không nhét logic vào router
- Có `app/schemas/` để quản lý request/response schema bằng `BaseModel`
- Có thể dùng ngay cho các endpoint cần bảo vệ
- Có luồng forgot/reset password qua email hoạt động được
- [x] TASK 2.1A / 2.1B đã hoàn tất, sẵn sàng chuyển sang TASK 2.2

### Acceptance criteria

- [x] User hợp lệ đăng nhập thành công và nhận token/session.
- [x] User sai credentials bị từ chối đúng lỗi.
- [x] Endpoint bảo vệ có thể đọc current user từ request context.
- [x] Token không hợp lệ hoặc hết hạn bị chặn đúng cách.
- [x] Không hardcode secret, password hash, hoặc logic auth trong router.
- [x] User có thể yêu cầu reset mật khẩu qua email mà không lộ account existence.
- [x] User có thể reset mật khẩu bằng token hợp lệ trong thời gian cho phép.

### Checklist theo dõi

- [x] Xác định format credential cho MVP
- [x] Tạo `app/schemas/auth.py` với `LoginRequest`, `LoginResponse`, `TokenResponse` nếu cần
- [x] Tạo `app/schemas/user.py` với `UserOut` hoặc schema user tối thiểu
- [x] Implement password verification / credential validation
- [x] Implement token generation và token parsing
- [x] Tạo dependency `get_current_user` hoặc tương đương
- [x] Tạo endpoint login tối thiểu
- [x] Tạo lỗi auth chuẩn hóa cho các case phổ biến
- [x] Chuẩn bị endpoint profile/me nếu cần cho test và UI

### Implementation notes

- Ưu tiên đơn giản và nhất quán với cấu trúc `app/core/` và `app/api/deps.py` hiện có.
- Nếu đã có schema user trong database thì bám schema đó, không tự tạo model auth lệch chuẩn.
- Nếu chưa cần refresh token ở MVP thì chỉ dùng access token/session ngắn gọn.
- Tất cả logic verify credentials nên nằm ở service/auth utility, không để trong dependency.

### Dependencies

- Skeleton project từ Epic 1
- Config runtime và dependency wiring từ Epic 1
- Schema user/role trong `docs/database/schema.sql`

---

## TASK 2.2 — Implement RBAC/PBAC policy layer

### Mục tiêu

Tạo policy layer để kiểm soát quyền truy cập theo vai trò và theo hành động cụ thể trong từng module, đúng hướng tách `policies/` trong architecture.

### Phạm vi công việc

- Xác định mô hình phân quyền MVP:
  - role-based checks cho quyền lớn
  - action-based checks cho hành động cụ thể
  - nếu cần, kết hợp thêm ownership check
- Thiết kế policy primitives:
  - `can_read_listing`
  - `can_create_listing`
  - `can_update_listing`
  - `can_manage_client`
  - hoặc bộ helper tương tự theo naming dự án
- Tạo lớp policy dùng được ở nhiều tầng:
  - FastAPI dependency
  - service guard
  - utility check trong orchestrator nếu cần
- Chuẩn hóa mapping giữa role và permission:
  - role -> permissions
  - permission -> action scope
  - override nếu có super admin/admin
- Xác định chiến lược deny-by-default
- Tạo pattern trả lỗi quyền rõ ràng:
  - 401 cho chưa auth
  - 403 cho không đủ quyền
- Giữ cấu trúc đủ linh hoạt để mở rộng permission sau này mà không phá API hiện tại

### Output mong đợi

- Có policy layer có thể tái sử dụng
- Có helper check quyền theo vai trò và hành động
- Có chuẩn lỗi 401/403 nhất quán
- Có thể gắn quyền vào endpoint mà code vẫn sạch

### Acceptance criteria

- Có ít nhất một policy check hoạt động end-to-end.
- Endpoint bị chặn đúng khi thiếu quyền.
- Policy logic tách khỏi router và business service.
- Có thể map được role sang quyền mà không sửa nhiều code.
- Default deny hoạt động rõ ràng.

### Checklist theo dõi

- [x] Xác định danh sách role MVP
- [x] Xác định danh sách permission/action MVP
- [x] Implement policy helpers dùng chung
- [x] Implement dependency/guard cho endpoint protected
- [x] Chuẩn hóa response lỗi 403
- [x] Viết mapping role-permission đầu tiên
- [x] Chuẩn bị hook ownership check nếu cần

### Implementation notes

- Đừng gắn rule quyền trực tiếp vào router từng nơi nếu có thể gom bằng helper/dependency.
- Nếu module nào cần quyền riêng, hãy để policy file/module riêng, không copy-paste logic.
- MVP chỉ cần action + resource + role, chưa cần policy engine phức tạp.

### Dependencies

- Auth flow từ TASK 2.1
- Config/dependency layer từ Epic 1
- Quy ước role/permission từ schema và product MVP

---

## TASK 2.3 — Bảo vệ tenant isolation cho toàn bộ request

### Mục tiêu

Thiết kế và áp dụng cơ chế đảm bảo dữ liệu chỉ truy cập trong phạm vi tenant hiện tại, đặc biệt cho clients, listings, chat, và audit.

### Phạm vi công việc

- Xác định tenant context lấy từ đâu:
  - từ user đang đăng nhập
  - từ header/subdomain
  - từ claim trong token
  - hoặc kết hợp theo schema hiện có
- Tạo tenant context per request:
  - tenant id
  - tenant role/scope nếu cần
  - thông tin metadata liên quan
- Thiết kế guard tenant isolation:
  - verify tenant hiện tại trước khi query
  - không cho truy cập cross-tenant
  - enforce scoping ở service/repository layer
- Chuẩn hóa cách truyền tenant context xuyên suốt:
  - dependency
  - service arg
  - repository filter
- Tạo helper cho query scoping:
  - `filter_by_tenant`
  - `scope_to_tenant`
  - hoặc helper tương đương
- Xử lý case đặc biệt:
  - user không có tenant
  - tenant inactive
  - admin/super admin có scope rộng hơn nếu thiết kế cho phép
- Đảm bảo các module sau này phải đi qua tenant guard:
  - listings
  - clients
  - search
  - chat
  - audit

### Output mong đợi

- [x] Mọi request đều có tenant context rõ ràng
- [x] Query dữ liệu mặc định bị scope theo tenant
- [x] Có guard chặn cross-tenant access
- [x] Tenant isolation có thể cắm vào module khác mà không sửa cấu trúc lớn

### Acceptance criteria

- [x] Request của tenant A không thể đọc/sửa dữ liệu tenant B.
- [x] Tenant context được resolve nhất quán trong request lifecycle.
- [x] Repository/service có cách scope dữ liệu theo tenant rõ ràng.
- [x] Có lỗi rõ ràng khi tenant không hợp lệ hoặc thiếu context.
- [x] Không phụ thuộc vào việc dev “nhớ lọc tenant” bằng tay ở mọi nơi.

### Checklist theo dõi

- [x] Xác định nguồn tenant context chính thức
- [x] Implement dependency resolve tenant context
- [x] Implement guard chặn cross-tenant access
- [x] Implement helper scope query theo tenant
- [x] Gắn tenant context vào auth principal nếu cần
- [x] Chuẩn hóa lỗi cho tenant missing/invalid
- [x] Chuẩn bị cách áp dụng vào repository/service của listings và clients

### Implementation notes

- Tenant isolation nên được enforce ở nhiều lớp, tối thiểu là dependency + repository filter.
- Không nên chỉ dựa vào frontend truyền tenant id.
- Nếu admin có quyền cross-tenant thì rule này phải được encode rõ ràng, không để “ngoại lệ ngầm”.
- Hãy ưu tiên chống quên lọc tenant ở tầng persistence hơn là chỉ tin vào service.

### Dependencies

- Auth từ TASK 2.1
- Policy layer từ TASK 2.2
- Schema tenant/user relation từ `docs/database/schema.sql`

---

## TASK 2.4 — Chuẩn hóa seed user/role cho môi trường dev

### Mục tiêu

Tạo bộ dữ liệu dev tối thiểu cho admin và user nghiệp vụ để team có thể test nhanh các API cần quyền.

### Phạm vi công việc

- Xác định bộ seed tối thiểu cho môi trường local/dev:
  - 1 admin
  - 1 broker/user nghiệp vụ
  - 1 role hoặc permission set mẫu nếu cần
- Tạo mapping role-permission cho seed data
- Tạo user mẫu có thể login được ngay
- Đảm bảo seed chạy an toàn:
  - idempotent hoặc có kiểm tra tồn tại
  - không tạo trùng dữ liệu mỗi lần chạy
- Chuẩn hóa credential dev:
  - username/email
  - password mặc định
  - hướng dẫn đổi password nếu cần
- Nếu có tenant mẫu, seed luôn tenant tương ứng để test isolation
- Gắn seed vào flow setup local/dev để dễ onboarding

### Output mong đợi

- [x] Có tài khoản dev dùng ngay để test auth/policy
- [x] Có role/permission sample để verify quyền
- [x] Có tenant seed nếu cần cho luồng isolation

### Acceptance criteria

- [x] Dev có thể chạy seed và đăng nhập bằng tài khoản mẫu.
- [x] Seed không làm hỏng dữ liệu khi chạy lại.
- [x] Role và permission mẫu đủ để test endpoint protected.
- [x] Nếu có tenant seed thì user mẫu được gắn đúng tenant.

### Checklist theo dõi

- [x] Xác định danh sách seed user cần có
- [x] Xác định danh sách role/permission cần có
- [x] Implement seed script hoặc migration seed
- [x] Đảm bảo seed idempotent
- [x] Gắn user seed vào tenant seed nếu cần
- [x] Cập nhật README/.env.example nếu có credential dev
- [x] Kiểm tra login và quyền của user seed
- [x] Seed tạo sẵn dữ liệu test cho listing, client, chat, search để verify tenant scope

### Implementation notes

- Seed data nên phục vụ testing, không nên pha logic sản phẩm vào đây.
- Không dùng password thực hoặc secret thật trong seed.
- Nếu schema đã có dữ liệu bootstrap mặc định thì chỉ chuẩn hóa lại cho nhất quán.

### Dependencies

- Auth flow từ TASK 2.1
- Role/permission mapping từ TASK 2.2
- Tenant context từ TASK 2.3

---

## Recommended implementation order

### Phase A — Identity core

1. TASK 2.1 — Implement đăng nhập và xác thực người dùng
2. TASK 2.1A — Implement quên mật khẩu (forgot password)
3. TASK 2.1B — Implement reset mật khẩu qua email
4. TASK 2.4 — Chuẩn hóa seed user/role cho môi trường dev

### Phase B — Access control

5. TASK 2.2 — Implement RBAC/PBAC policy layer
6. TASK 2.3 — Bảo vệ tenant isolation cho toàn bộ request

### Phase C — Handoff

5. Rà lại integration points để cắm vào Epic 3, 4, 5, 6

---

## Gợi ý chia nhỏ Jira theo story/sub-task

### Story 1 — Authentication flow

**Sub-tasks:**

- Xác định credential format MVP
- Implement verify password / credential validation
- Implement token/session generation
- Tạo dependency lấy current user
- Tạo endpoint login/me tối thiểu

### Story 2 — RBAC/PBAC policy layer

**Sub-tasks:**

- Xác định roles và permissions MVP
- Implement helper check quyền
- Tạo guard cho endpoint protected
- Chuẩn hóa 401/403 response
- Test mapping role-permission

### Story 3 — Tenant isolation

**Sub-tasks:**

- Implement tenant context resolver
- Tạo helper scope query theo tenant
- Enforce guard ở service/repository
- Chặn cross-tenant access
- Test case tenant mismatch

### Story 4 — Dev seed data

**Sub-tasks:**

- Tạo seed admin/user
- Tạo seed role/permission
- Tạo tenant seed nếu cần
- Đảm bảo seed idempotent
- Verify login và quyền từ seed

---

## Suggested technical boundaries for Epic 2

### Nên làm

- Dùng FastAPI dependency cho auth và policy
- Enforce tenant scoping ở nhiều lớp
- Có role/permission map rõ ràng
- Seed data tối thiểu để test nhanh
- Giữ auth/policy tách khỏi business module

### Không nên làm

- Làm auth đa kênh quá sớm
- Xây policy engine generic quá mức
- Cho phép query cross-tenant bằng default
- Nhét logic quyền vào từng router rời rạc
- Tối ưu hóa IAM vượt quá MVP

---

## Definition of ready cho Epic 3

Epic 3 chỉ nên bắt đầu khi:

- User đăng nhập được và auth dependency hoạt động
- Policy layer chặn được endpoint theo quyền
- Tenant isolation đã enforce ở request/data access level
- Seed data dev có thể dùng để test nhanh quyền và tenant
- Team không cần tranh luận lại về cách resolve current user / tenant context

---

## Notes for Jira import

Nếu muốn import sang Jira, có thể tách file này thành:

- `Epic`
- `Story`
- `Sub-task`
- `Acceptance Criteria`
- `Dependencies`
- `Implementation notes`

File này đã viết theo format đủ để chuyển tiếp sang Jira gần như trực tiếp.
