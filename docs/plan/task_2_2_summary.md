# TASK 2.2 Tutorial — RBAC flow trong router FastAPI

Tài liệu này viết theo kiểu step by step, tập trung vào cách một router dùng dependency để check quyền RBAC.

Mục tiêu là sau khi đọc xong, bạn có thể hiểu:

- router nhận request như thế nào
- dependency RBAC được gắn vào router ra sao
- quyền được check ở đâu
- tenant và ownership đi theo flow nào
- file nào nên đọc trước khi sửa code

---

## 1. TASK 2.2 là gì

TASK 2.2 là phần xây dựng lớp kiểm tra quyền cho hệ thống.

Trong project hiện tại, ta giữ 3 ý chính:

- **Authentication**: user phải đăng nhập trước
- **RBAC**: user phải có role/permission phù hợp để vào endpoint
- **Ownership / tenant guard**: một số request còn phải đúng tenant hoặc đúng tài nguyên của user

Điểm quan trọng nhất:

- Router **không** tự kiểm tra quyền bằng if/else dài
- Router chỉ gắn dependency
- Dependency sẽ gọi helper RBAC
- Helper RBAC sẽ quyết định allow / deny

---

## 2. Flow tổng quát của một request có check quyền

Flow chuẩn hiện tại là:

1. Client gửi request vào router
2. FastAPI chạy dependency auth để lấy `current_user`
3. Router gắn thêm dependency RBAC bằng `permission_guard(resource, action)`
4. Dependency RBAC gọi `require_permission(...)`
5. `require_permission(...)` gọi `evaluate_rbac(...)`
6. `evaluate_rbac(...)` kiểm tra:
   - user có tồn tại không
   - tenant có khớp không
   - role có đặc quyền không
   - permission trong DB có đúng không
   - role map mặc định có cho phép không
7. Nếu pass → route chạy tiếp
8. Nếu fail → trả `401` hoặc `403`

Một câu dễ nhớ:

> Router chỉ khai báo quyền, dependency mới là nơi thực sự chặn request.

---

## 3. Các file cần đọc trước

### 3.1 `app/api/routers/listing.py`

Đây là router demo RBAC dễ nhìn nhất.
Nó có các route:

- `GET /listings`
- `POST /listings`
- `PATCH /listings/{listing_id}`
- `DELETE /listings/{listing_id}`

Mỗi route gắn một permission khác nhau.

### 3.2 `app/api/dependencies/rbac.py`

File này nối FastAPI với lớp RBAC.
Nó chứa `permission_guard()` và `permission_allowed()`.

### 3.3 `app/core/rbac.py`

Đây là nơi chứa logic quyết định quyền:

- `AccessContext`
- `evaluate_rbac()`
- `require_permission()`
- `can_access()`
- `can_access_own_resource()`

### 3.4 `app/repositories/permission_repository.py`

File này đọc permission thật từ DB theo role.

### 3.5 `app/api/dependencies/auth.py`

File này tạo `current_user` từ token.
Nếu không có user thì RBAC không chạy được.

---

## 4. Bắt đầu từ một router thật

Mở `app/api/routers/listing.py`.

### Code hiện tại

```python
"""Listing API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard

listing_router = APIRouter(prefix="/listings", tags=["listings"])


@listing_router.get("", summary="List listings")
def list_listings(current_user=Depends(permission_guard("listing", "read"))) -> dict[str, str]:
    return {"message": f"listing read granted for {current_user.email}"}
```

### Cách đọc đoạn này

- `listing_router` tạo group route `/listings`
- `permission_guard("listing", "read")` nghĩa là route này cần quyền `listing.read`
- nếu user không có quyền đó → request bị chặn ngay từ dependency
- nếu user có quyền → route chạy tiếp và trả message

### Điểm cần nhớ

Router không hề tự kiểm tra quyền.
Router chỉ khai báo dependency.

---

## 5. `permission_guard()` hoạt động thế nào

Mở `app/api/dependencies/rbac.py`.

### Code chính

```python
"""RBAC-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated, Callable

from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.models.user import User
from app.core.rbac import can_access, require_permission
from app.repositories.permission_repository import PermissionDatabaseService, build_permission_db

PermissionDbDep = Annotated[PermissionDatabaseService, Depends(build_permission_db)]


def permission_guard(resource: str, action: str) -> Callable[[PermissionDbDep, CurrentUserDep], User]:
    async def _guard(permission_db: PermissionDbDep, current_user: CurrentUserDep) -> User:
        require_permission(permission_db, user=current_user, resource=resource, action=action, tenant_id=current_user.tenant_id)
        return current_user

    return _guard
```

### Cách đọc step by step

#### Bước 1
`permission_guard(resource, action)` là một hàm tạo dependency.

#### Bước 2
Khi router gọi:

```python
Depends(permission_guard("listing", "read"))
```

FastAPI sẽ tạo ra một dependency thực tế để kiểm tra `listing.read`.

#### Bước 3
Bên trong `_guard()`:

- lấy `permission_db`
- lấy `current_user`
- gọi `require_permission(...)`

#### Bước 4
Nếu `require_permission(...)` không raise lỗi thì user được phép đi tiếp.

#### Bước 5
Dependency trả lại `current_user` cho route sử dụng.

---

## 6. `require_permission()` làm gì

Mở `app/core/rbac.py`.

### Code chính

```python
def require_permission(permission_db: PermissionDatabaseService, *, user: User | None, resource: str, action: str, tenant_id: int | None = None) -> None:
    if user is None:
        raise AuthenticationError("Missing authenticated user")

    decision = evaluate_rbac(
        permission_db,
        AccessContext(user=user, resource=resource, action=action, tenant_id=tenant_id),
    )
    if not decision.allowed:
        raise PermissionDeniedError(decision.reason or "Not enough permissions")
```

### Ý nghĩa

Hàm này đóng vai trò “cửa kiểm tra”.

- chưa login → `401`
- login rồi nhưng thiếu quyền → `403`
- đủ quyền → không làm gì, cho đi tiếp

### Tại sao cần hàm này

Vì router không nên tự viết logic kiểu:

```python
if user.role != ...:
    ...
```

Làm như vậy sẽ:

- khó đọc
- khó test
- dễ copy-paste sai

---

## 7. `evaluate_rbac()` là lõi quyết định allow/deny

Cùng file `app/core/rbac.py`.

### Code chính

```python
def evaluate_rbac(permission_db: PermissionDatabaseService, context: AccessContext) -> AccessDecision:
    user = context.user
    if user is None:
        return AccessDecision(False, "Unauthenticated")

    if not _is_tenant_scoped(user, context.tenant_id):
        return AccessDecision(False, "Tenant scope mismatch")

    role_code = _user_role_code(user)
    if role_code in {"SUPER_ADMIN", "TENANT_ADMIN"}:
        return AccessDecision(True)

    permission_codes = _user_permission_codes(permission_db, user)
    required_code = _required_permission(context)
    if required_code in permission_codes:
        return AccessDecision(True)

    role_scope_permissions = MVP_ROLE_PERMISSION_MAP.get(role_code or "", set())
    if required_code in role_scope_permissions or f"{context.resource}.*" in role_scope_permissions:
        return AccessDecision(True)

    if _ROLE_SCOPE_WILDCARD in permission_codes or f"{context.resource}.*" in permission_codes:
        return AccessDecision(True)

    return AccessDecision(False, f"Missing permission: {required_code}")
```

### Đọc theo thứ tự

#### Bước 1 — có user chưa?
Nếu chưa có user → deny ngay.

#### Bước 2 — tenant có đúng không?
Nếu tenant hiện tại không khớp với tenant của request → deny.

#### Bước 3 — role đặc biệt có được ưu tiên không?
Hiện tại:

- `SUPER_ADMIN` → pass
- `TENANT_ADMIN` → pass

#### Bước 4 — role có permission đúng không?
Ví dụ cần `listing.read`, role đó có permission này trong DB → pass.

#### Bước 5 — map mặc định của MVP có cho phép không?
Nếu role được khai báo trong `MVP_ROLE_PERMISSION_MAP` có quyền đó → pass.

#### Bước 6 — wildcard có không?
Nếu role có `*` hoặc resource wildcard → pass.

#### Bước 7 — không có gì đúng thì deny
Trả về lý do thiếu permission.

---

## 8. `MVP_ROLE_PERMISSION_MAP` dùng để làm gì

Trong `app/core/rbac.py` có map role mặc định:

```python
MVP_ROLE_PERMISSION_MAP: dict[str, set[str]] = {
    "SUPER_ADMIN": {"*"},
    "TENANT_ADMIN": {
        "auth.read",
        "auth.update",
        "listing.read",
        "listing.create",
        "listing.update",
        "listing.delete",
        "client.read",
        "client.create",
        "client.update",
        "client.delete",
        "search.read",
        "search.create",
        "chat.read",
        "chat.create",
    },
    "BROKER": {
        "auth.read",
        "listing.read",
        "listing.create",
        "listing.update",
        "client.read",
        "client.create",
        "client.update",
        "search.read",
        "search.create",
        "chat.read",
        "chat.create",
    },
}
```

### Ý nghĩa

Đây là quyền mặc định theo role cho MVP.
Nó giúp project dễ chạy ngay trong giai đoạn đầu.

### Ví dụ đọc nhanh

- `BROKER` có `listing.read`
- `BROKER` có `client.create`
- `BROKER` không có quyền quản trị hệ thống

---

## 9. Permission thật được đọc từ DB như thế nào

Mở `app/repositories/permission_repository.py`.

### Code chính

```python
class PermissionDatabaseService(DatabaseService):
    def list_for_role(self, role_id: int, effect: str = "allow") -> list[Permission]:
        stmt = (
            select(Permission)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role_id, RolePermission.effect == effect)
        )
        return list(self.session.scalars(stmt).all())
```

### Ý nghĩa

File này query DB để biết role nào có permission nào.

Nói ngắn gọn:

- `role_permissions` là bảng nối
- `PermissionDatabaseService` đọc bảng đó
- `core/rbac.py` dùng dữ liệu này để quyết định allow/deny

---

## 10. Ownership check đi vào flow ở đâu

Ngoài RBAC, một số endpoint còn cần ownership.

### Code chính

```python
def can_access_own_resource(*, current_user: User, owner_user_id: int | None) -> bool:
    if current_user.role and current_user.role.code == "SUPER_ADMIN":
        return True
    return owner_user_id is not None and current_user.id == owner_user_id
```

### Ý nghĩa

- `SUPER_ADMIN` luôn qua
- nếu `current_user.id == owner_user_id` → qua
- còn lại → không qua

### Khi nào dùng

Khi thao tác trên resource cá nhân, ví dụ:

- client thuộc broker nào
- listing do ai tạo
- chat session do ai sở hữu

---

## 11. Xem router auth để hiểu auth + RBAC cùng nhau

Mở `app/api/routers/auth.py`.

### Demo route chỉ cần auth

```python
@auth_router.get("/me", response_model=UserPublic)
def me(current_user: CurrentUserDep) -> UserPublic:
    return UserPublic(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        tenant_id=current_user.tenant_id,
        status=current_user.status,
    )
```

### Cách đọc

- route này chỉ cần đăng nhập
- không cần permission riêng
- chỉ lấy thông tin user hiện tại

### Demo route có RBAC

```python
@auth_router.get(
    "/me/permission-check",
    summary="Demo endpoint for permission guard",
    responses={
        200: {"description": "Permission granted"},
        401: COMMON_ERROR_RESPONSES[401],
        403: COMMON_ERROR_RESPONSES[403],
    },
)
def me_permission_check(current_user=Depends(permission_guard("user", "read"))):
    return {"message": f"permission granted for {current_user.email}"}
```

### Cách đọc

- route này yêu cầu quyền `user.read`
- nếu không có quyền → bị chặn trước khi vào body
- nếu có quyền → trả message thành công

### Demo route ownership

```python
@auth_router.get(
    "/me/owner-check",
    summary="Demo endpoint for ownership check",
    responses={
        200: {"description": "Ownership granted"},
        401: COMMON_ERROR_RESPONSES[401],
        403: COMMON_ERROR_RESPONSES[403],
    },
)
def me_owner_check(current_user: CurrentUserDep, owner_user_id: int) -> dict[str, str]:
    from app.core.rbac import can_access_own_resource

    if not can_access_own_resource(current_user=current_user, owner_user_id=owner_user_id):
        raise PermissionDeniedError("Not enough permissions")
    return {"message": f"ownership granted for {current_user.email}"}
```

---

## 12. Cách đọc các router khác

Các router khác đang theo cùng một mẫu.

### `app/api/routers/client.py`

```python
@client_router.post("")
def create_client(current_user=Depends(permission_guard("client", "create"))):
    return {"message": f"client create granted for {current_user.email}"}
```

### `app/api/routers/search.py`

```python
@search_router.get("")
def search_listings(current_user=Depends(permission_guard("search", "read"))):
    return {"message": f"search read granted for {current_user.email}"}
```

### `app/api/routers/chat.py`

```python
@chat_router.post("")
def create_chat_message(current_user=Depends(permission_guard("chat", "create"))):
    return {"message": f"chat create granted for {current_user.email}"}
```

### Mẫu chung

- route khai báo `permission_guard(resource, action)`
- dependency tự check quyền
- router chỉ lo xử lý business khi đã qua guard

---

## 13. Tenant context đi vào flow ở đâu

Trong RBAC hiện tại, tenant được check ngay trong `evaluate_rbac()`.

### Ý tưởng

- user phải thuộc tenant hiện tại
- nếu tenant mismatch thì deny
- super admin có thể được cho qua theo rule riêng nếu cần

### Tại sao quan trọng

Vì RBAC mà không có tenant guard thì user có thể đọc dữ liệu ngoài phạm vi.

---

## 14. Seed data giúp test flow thế nào

Mở `app/seeds/initial.py`.

### Flow seed cơ bản

1. tạo tenant demo
2. tạo role demo
3. tạo permission demo
4. gắn `role_permissions`
5. tạo user mẫu

### Mục đích

Sau khi seed xong, bạn có thể test ngay:

- login
- permission check
- ownership check
- tenant scoping

---

## 15. Cách debug nếu route bị 403

Khi route bị chặn, kiểm tra theo thứ tự:

1. User đã login chưa?
2. Token có đọc được không?
3. User có role đúng không?
4. Role có permission đó không?
5. Tenant có khớp không?
6. Route đang yêu cầu `resource.action` nào?
7. DB seed đã tạo `role_permissions` chưa?

### Ví dụ

Nếu route khai báo:

```python
Depends(permission_guard("listing", "delete"))
```

thì bạn phải kiểm tra xem role của user có `listing.delete` hay không.

---

## 16. Công thức nhớ nhanh

Nếu muốn nhớ ngắn gọn, chỉ cần nhớ công thức này:

> `Router -> permission_guard -> require_permission -> evaluate_rbac -> allow/deny`

Và nếu là resource cá nhân thì thêm:

> `Router -> ownership check -> allow/deny`

---

## 17. Kết luận

Khi đọc hoặc sửa code RBAC trong project này, bạn nên nhớ:

- `app/api/routers/*` chỉ gắn dependency
- `app/api/dependencies/rbac.py` là cầu nối FastAPI ↔ RBAC
- `app/core/rbac.py` là nơi quyết định quyền
- `app/repositories/permission_repository.py` đọc permission từ DB
- `app/seeds/initial.py` tạo dữ liệu để test nhanh

Nếu bạn hiểu được flow của `listing.py`, bạn sẽ đọc được gần như toàn bộ router còn lại theo cùng một pattern.
