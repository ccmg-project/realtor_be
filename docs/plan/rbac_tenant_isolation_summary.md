# TASK 2.2 Tutorial — RBAC flow trong router FastAPI

Tài liệu này viết theo kiểu step by step, tập trung vào cách một router dùng dependency để check quyền RBAC và tenant context.

Mục tiêu là sau khi đọc xong, bạn có thể hiểu:

- router nhận request như thế nào
- dependency RBAC và tenant được gắn vào router ra sao
- quyền và tenant được check ở đâu
- `current_user`, `tenant_id`, `user_id` đi từ file nào sang file nào
- file nào nên đọc trước khi sửa code

---

## 1. TASK 2.2 là gì

TASK 2.2 là phần xây dựng lớp kiểm tra quyền cho hệ thống.

Trong project hiện tại, ta giữ 3 ý chính:

- **Authentication**: user phải đăng nhập trước
- **RBAC**: user phải có role/permission phù hợp để vào endpoint
- **Tenant isolation**: request phải thuộc đúng tenant, không được đi sang tenant khác

Điểm quan trọng nhất:

- Router **không** tự kiểm tra quyền bằng `if/else`
- Router chỉ gắn dependency
- Dependency sẽ gọi helper RBAC / tenant
- Helper RBAC / tenant mới quyết định allow / deny

---

## 2. Flow tổng quát của một request có check quyền

Flow chuẩn hiện tại là:

1. Client gửi request vào router
2. FastAPI chạy dependency auth để lấy `current_user`
3. Router gắn thêm dependency tenant bằng `TenantContextDep`
4. Router gắn thêm dependency RBAC bằng `permission_guard(resource, action)`
5. Dependency tenant gọi `get_tenant_context(...)`
6. `get_tenant_context(...)` dùng `current_user` để tạo `TenantContext`
7. Dependency RBAC gọi `require_permission(...)`
8. `require_permission(...)` gọi `evaluate_rbac(...)`
9. `evaluate_rbac(...)` kiểm tra:
   - user có tồn tại không
   - tenant có khớp không
   - role có đặc quyền không
   - permission trong DB có đúng không
   - role map mặc định có cho phép không
10. Nếu pass → route chạy tiếp
11. Nếu fail → trả `401` hoặc `403`

Một câu dễ nhớ:

> Router chỉ khai báo quyền và tenant, dependency mới là nơi thực sự chặn request.

---

## 3. Các file cần đọc trước

### 3.1 `app/api/routers/listing.py`

Đây là router demo dễ nhìn nhất.
Nó có các route:

- `GET /listings`
- `POST /listings`
- `PATCH /listings/{listing_id}`
- `DELETE /listings/{listing_id}`

Router này đã được gắn tenant guard ở mức router-level và RBAC ở mức endpoint-level.

### 3.2 `app/api/dependencies/tenant.py`

File này nối FastAPI với lớp tenant context.
Nó chứa `TenantContextDep`, `TenantIdDep`, và helper `require_same_tenant()`.

### 3.3 `app/api/dependencies/auth.py`

File này tạo `current_user` từ token.
Nếu không có user thì RBAC và tenant guard không chạy được.

### 3.4 `app/api/dependencies/rbac.py`

File này nối FastAPI với lớp RBAC.
Nó chứa `permission_guard()` và `permission_allowed()`.

### 3.5 `app/security/tenant.py`

Đây là nơi lấy `tenant_id` và `user_id` từ `current_user`.

### 3.6 `app/security/rbac.py`

Đây là nơi chứa logic quyết định quyền:

- `AccessContext`
- `evaluate_rbac()`
- `require_permission()`
- `can_access()`

### 3.7 `app/repositories/permission_repository.py`

File này đọc permission thật từ DB theo role.

---

## 4. Bắt đầu từ một router thật

Mở `app/api/routers/listing.py`.

### Code hiện tại

```python
"""Listing API placeholders with RBAC guards."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import TenantContextDep

listing_router = APIRouter(prefix="/listings", tags=["listings"], dependencies=[Depends(TenantContextDep)])


@listing_router.get("", summary="List listings")
def list_listings(current_user=Depends(permission_guard("listing", "read"))) -> dict[str, str]:
    return {"message": f"listing read granted for {current_user.email}"}
```

### Cách đọc đoạn này

- `listing_router` tạo group route `/listings`
- `dependencies=[Depends(TenantContextDep)]` nghĩa là tất cả endpoint trong router này đều phải đi qua tenant context trước
- `permission_guard("listing", "read")` nghĩa là route này cần quyền `listing.read`
- nếu user không có quyền đó → request bị chặn ngay từ dependency
- nếu user có quyền → route chạy tiếp và trả message

### Điểm cần nhớ

Router không tự kiểm tra quyền.
Router chỉ khai báo dependency.

---

## 5. `TenantContextDep` hoạt động thế nào

Mở `app/api/dependencies/tenant.py`.

### Code chính

```python
"""Tenant-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.models.user import User
from app.security.exceptions import AuthenticationError, PermissionDeniedError
from app.security.tenant import TenantContext, require_tenant_scope, resolve_tenant_context


async def get_tenant_context(current_user: CurrentUserDep) -> TenantContext:
    return require_tenant_scope(current_user)


TenantContextDep = Annotated[TenantContext, Depends(get_tenant_context)]
```

### Cách đọc step by step

#### Bước 1
Router dùng:

```python
Depends(TenantContextDep)
```

#### Bước 2
`TenantContextDep` là alias của:

```python
Depends(get_tenant_context)
```

#### Bước 3
`get_tenant_context()` cần `current_user`.

#### Bước 4
`current_user` lại là `CurrentUserDep`.

#### Bước 5
FastAPI tiếp tục đi tìm `CurrentUserDep` ở file auth.

### Ý nghĩa

Tenant context **không tự sinh ra**.
Nó được tạo từ `current_user`.

---

## 6. `CurrentUserDep` lấy user từ đâu

Mở `app/api/dependencies/auth.py`.

### Code chính

```python
"""Authentication-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header

from app.security.exceptions import AuthenticationError
from app.models.user import User
from app.repositories.password_reset_repository import PasswordResetDatabaseService, build_password_reset_db
from app.repositories.session_repository import SessionDatabaseService, build_session_db
from app.repositories.user_repository import UserDatabaseService, build_user_db
from app.services.auth import AuthService

UserDbDep = Annotated[UserDatabaseService, Depends(build_user_db)]
SessionDbDep = Annotated[SessionDatabaseService, Depends(build_session_db)]
PasswordResetDbDep = Annotated[PasswordResetDatabaseService, Depends(build_password_reset_db)]
AccessTokenDep = Annotated[str | None, Header(alias="Authorization")]
RefreshTokenDep = Annotated[str | None, Header(alias="X-Refresh-Token")]


async def get_current_user(access_token: AccessTokenDep, user_db: UserDbDep) -> User:
    if not access_token:
        raise AuthenticationError("Missing authorization header")

    scheme, _, token = access_token.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError("Missing authorization header")

    service = AuthService(user_db)
    return service.current_user_from_access_token(token)


CurrentUserDep = Annotated[User, Depends(get_current_user)]
```

### Cách đọc step by step

#### Bước 1 — FastAPI đọc header `Authorization`

```python
AccessTokenDep = Annotated[str | None, Header(alias="Authorization")]
```

Điều này có nghĩa là FastAPI sẽ lấy giá trị từ:

```http
Authorization: Bearer <token>
```

#### Bước 2 — `get_current_user()` nhận chuỗi header đó

Ví dụ:

```python
"Bearer eyJhbGciOi..."
```

#### Bước 3 — tách ra `Bearer` và token thật

```python
scheme, _, token = access_token.partition(" ")
```

#### Bước 4 — gọi `AuthService.current_user_from_access_token(token)`

Đây là lúc token được decode và đổi thành `User`.

---

## 7. Vì sao từ Authorization lại lấy được current user

Mở `app/services/auth.py`.

### Code chính

```python
def current_user_from_access_token(self, access_token: str):
    payload = decode_access_token(access_token)
    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Invalid or expired token")

    user = self.user_db.find_by_id(int(user_id))
    if user is None:
        raise AuthenticationError("Invalid or expired token")
    return user
```

### Cách hiểu dễ nhất

Authorization header **không chứa trực tiếp user**.
Nó chỉ chứa **token**.

Token đó được decode ra payload.
Trong payload có field `sub`, và `sub` là `user_id`.
Sau đó:

- lấy `user_id`
- query DB
- lấy user thật
- trả về `current_user`

### Dòng chảy thực tế

1. Request gửi header:

```http
Authorization: Bearer abc.def.ghi
```

2. `get_current_user()` lấy `abc.def.ghi`
3. `decode_access_token()` giải mã token
4. payload trả về có `sub = "12"`
5. `user_db.find_by_id(12)` lấy user từ DB
6. User đó chính là `current_user`

---

## 8. `TenantContext` lấy `tenant_id` và `user_id` ở đâu

Mở `app/security/tenant.py`.

### Code chính

```python
"""Tenant context helpers and request-level guards."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Select

from app.models.user import User
from app.security.exceptions import PermissionDeniedError


@dataclass(frozen=True)
class TenantContext:
    tenant_id: int
    user_id: int
    user_role: str | None = None

    @property
    def is_super_admin(self) -> bool:
        return self.user_role == "SUPER_ADMIN"


def resolve_tenant_context(current_user: User) -> TenantContext:
    tenant_id = current_user.tenant_id
    if tenant_id is None:
        raise PermissionDeniedError("Missing tenant context")
    return TenantContext(
        tenant_id=tenant_id,
        user_id=current_user.id,
        user_role=current_user.role.code if current_user.role else None,
    )
```

### Cách đọc

Ở đây tenant context được tạo từ `current_user`:

- `tenant_id = current_user.tenant_id`
- `user_id = current_user.id`
- `user_role = current_user.role.code`

### Nghĩa là gì

Tenant id **không lấy từ router**.
Tenant id **không lấy từ client gửi tay**.
Tenant id lấy từ user đã đăng nhập và đã được load từ DB.

---

## 9. `require_tenant_scope()` check ở đâu

Cũng trong `app/security/tenant.py`.

### Code chính

```python
def require_tenant_scope(current_user: User, tenant_id: int | None = None) -> TenantContext:
    context = resolve_tenant_context(current_user)
    if tenant_id is not None and context.tenant_id != tenant_id and not context.is_super_admin:
        raise PermissionDeniedError("Tenant scope mismatch")
    return context
```

### Ý nghĩa

Hàm này làm 2 việc:

1. tạo `TenantContext` từ user hiện tại
2. nếu có tenant được yêu cầu thì so sánh tenant

Nếu tenant không khớp:
- raise lỗi
- request bị chặn

### Check này chạy ở đâu

Nó chạy trong:

`app/api/dependencies/tenant.py`

qua hàm:

```python
async def get_tenant_context(current_user: CurrentUserDep) -> TenantContext:
    return require_tenant_scope(current_user)
```

---

## 10. RBAC check ở đâu

Mở `app/api/dependencies/rbac.py`.

### Code chính

```python
"""RBAC-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated, Callable

from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.models.user import User
from app.repositories.permission_repository import PermissionDatabaseService, build_permission_db
from app.security.rbac import can_access, require_permission

PermissionDbDep = Annotated[PermissionDatabaseService, Depends(build_permission_db)]


def permission_guard(resource: str, action: str) -> Callable[[PermissionDbDep, CurrentUserDep], User]:
    async def _guard(permission_db: PermissionDbDep, current_user: CurrentUserDep) -> User:
        require_permission(permission_db, user=current_user, resource=resource, action=action, tenant_id=current_user.tenant_id)
        return current_user

    return _guard
```

### Cách đọc step by step

#### Bước 1
Router gọi:

```python
Depends(permission_guard("listing", "read"))
```

#### Bước 2
FastAPI gọi `_guard()`.

#### Bước 3
`_guard()` nhận:
- `permission_db`
- `current_user`

#### Bước 4
`_guard()` gọi:

```python
require_permission(...)
```

#### Bước 5
Nếu không có quyền → raise lỗi.
Nếu có quyền → trả `current_user` ra route.

---

## 11. `require_permission()` làm gì

Mở `app/security/rbac.py`.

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

Hàm này là “cửa chặn” của RBAC.

- chưa login → `401`
- login rồi nhưng thiếu quyền → `403`
- đủ quyền → đi tiếp

---

## 12. `evaluate_rbac()` là lõi quyết định allow/deny

Cùng file `app/security/rbac.py`.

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

    if "*" in permission_codes or f"{context.resource}.*" in permission_codes:
        return AccessDecision(True)

    return AccessDecision(False, f"Missing permission: {required_code}")
```

### Đọc theo thứ tự

#### Bước 1 — có user chưa?
Nếu chưa có user → deny ngay.

#### Bước 2 — tenant có đúng không?
Nếu tenant hiện tại không khớp với tenant trong request → deny.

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

## 13. `MVP_ROLE_PERMISSION_MAP` dùng để làm gì

Trong `app/security/rbac.py` có map role mặc định:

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

## 14. Permission thật được đọc từ DB như thế nào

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
- `app/security/rbac.py` dùng dữ liệu này để quyết định allow/deny

---

## 15. Ownership check đi vào flow ở đâu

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

## 16. Cách đọc các router khác

Các router khác đang theo cùng một mẫu.

### `app/api/routers/client.py`

- router-level: tenant guard
- endpoint-level: RBAC

### `app/api/routers/search.py`

- router-level: tenant guard
- endpoint-level: RBAC

### `app/api/routers/chat.py`

- router-level: tenant guard
- endpoint-level: RBAC

### Mẫu chung

- router khai báo `TenantContextDep`
- endpoint khai báo `permission_guard(resource, action)`
- dependency tự check tenant + quyền
- router chỉ lo xử lý business khi đã qua guard

---

## 17. Nếu muốn debug request bị chặn thì đọc theo thứ tự nào

Khi route bị chặn, kiểm tra theo thứ tự:

1. User đã login chưa?
2. Token có đọc được không?
3. `current_user` đã được tạo chưa?
4. `tenant_id` trong `current_user` có tồn tại không?
5. `TenantContextDep` có pass không?
6. Route đang yêu cầu `resource.action` nào?
7. Role có permission đó không?
8. DB seed đã tạo `role_permissions` chưa?

### Ví dụ

Nếu route khai báo:

```python
Depends(permission_guard("listing", "delete"))
```

thì bạn phải kiểm tra xem role của user có `listing.delete` hay không.

---

## 18. Công thức nhớ nhanh

Nếu muốn nhớ ngắn gọn, chỉ cần nhớ công thức này:

> `Router -> TenantContextDep -> CurrentUserDep -> AuthService -> DB -> User -> TenantContext`

và

> `Router -> permission_guard -> require_permission -> evaluate_rbac -> allow/deny`

Nếu là resource cá nhân thì thêm:

> `Router -> ownership check -> allow/deny`

---

## 19. Kết luận

Khi đọc hoặc sửa code RBAC và tenant trong project này, bạn nên nhớ:

- `app/api/routers/*` chỉ gắn dependency
- `app/api/dependencies/auth.py` tạo `current_user` từ token
- `app/api/dependencies/tenant.py` tạo `TenantContext` từ `current_user`
- `app/api/dependencies/rbac.py` là cầu nối FastAPI ↔ RBAC
- `app/security/tenant.py` là nơi lấy `tenant_id` và `user_id`
- `app/security/rbac.py` là nơi quyết định quyền
- `app/repositories/permission_repository.py` đọc permission từ DB

Nếu bạn hiểu được flow của `listing.py`, bạn sẽ đọc được gần như toàn bộ router còn lại theo cùng một pattern.
