# Task plan — Epic 3 / TASK 3.3 Import listing ban đầu

## Goal

Bổ sung pipeline import listing ban đầu cho MVP, theo hướng đơn giản, traceable, và không phá tenant isolation. Ưu tiên import từ JSON payload hoặc JSON file skeleton trước; nếu codebase đã có upload/file layer phù hợp thì có thể mở rộng sau.

## Scope for this session

- Đọc contract hiện tại của listing model / repository / service / router.
- Xác định input format import MVP khả thi nhất với codebase.
- Bổ sung schemas + service + repository/helper cần thiết.
- Tạo endpoint import tối thiểu nếu cần.
- Ghi nhận findings và cập nhật progress sau mỗi bước.

## Current hypotheses

- Codebase đã có `import_jobs` model nhưng chưa có import pipeline end-to-end.
- MVP hợp lý nhất là import JSON payload hoặc job skeleton qua API nội bộ, tránh làm file upload phức tạp ngay.
- Import phải scope theo tenant và tái sử dụng listing service/repository hiện có.

## Phases

### Phase 1 — Research and contract review [in_progress]
- Read listing model/repository/service/router/schemas and API inventory.
- Confirm existing job/import support in codebase.
- Identify missing pieces for TASK 3.3.

### Phase 2 — Design MVP import contract [pending]
- Choose the import input format.
- Define request/response schemas and job status contract.
- Decide whether import is sync API or job-like skeleton.

### Phase 3 — Implement import pipeline [pending]
- Add parser/mapping/validation.
- Add batch persistence logic.
- Add endpoint(s) and error reporting.
- Ensure tenant scoping and ownership defaults.

### Phase 4 — Verify and document [pending]
- Run lint/read diagnostics for edited files.
- Record findings and progress.
- Summarize what was added and any constraints.

## Decisions log

- Use the simplest MVP-first import shape unless codebase already exposes a better contract.
- Prefer reusing existing listing service/repository and `import_jobs` ORM if possible.

## Risks / unknowns

- Whether there is already a job/worker framework to attach import to.
- Whether endpoint should accept file upload or JSON payload for MVP.
- Whether `app/api/routers/listing.py` already has room for import routes or needs extension.
