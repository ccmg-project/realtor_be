# TASK 2.2 Tutorial — RBAC / PBAC policy layer

Tài liệu này viết theo kiểu tutorial, đọc từ trên xuống dưới.
Mục tiêu là sau khi đọc xong, bạn có thể hiểu:

- vì sao TASK 2.2 cần làm
- code nằm ở file nào
- router gọi dependency nào
- policy quyết định quyền ra sao
- tenant và ownership đi theo flow nào
- cách đọc code trong project mà không bị rối

---

## 1. TASK 2.2 là gì

TASK 2.2 là phần tạo **policy layer** cho hệ thống.

Nói đơn giản:
- user đăng nhập xong chưa đủ
- user còn phải có quyền đúng để đi vào từng endpoint
- một số request còn phải đúng tenant
- một số request cần check ownership

Mục tiêu của TASK 2.2 là làm cho các rule này được viết ra rõ ràng, dùng lại được, và không nhét logic vào router.

---

## 2. Ý tưởng tổng quát

Mỗi request sẽ đi theo flow này:

1. Router nhận request
2. Router gọi dependency auth để lấy `current_user`
3. Nếu endpoint cần quyền, router gọi thêm dependency policy
4. Dependency policy gọi `require_permission()`
5. `require_permission()` gọi `evaluate_policy()`
6. `evaluate_policy()` kiểm tra user, tenant, role, permission
7. Nếu đúng → cho qua
8. Nếu sai → trả lỗi

Flow này là lõi của TASK 2.2.

---

## 3. Những file quan trọng cần đọc trước

### 3.1 `app/api/routers/auth.py`

Đây là router demo dễ hiểu nhất.
Nó có:
- `/auth/me`
- `/auth/me/permission-check`
- `/auth/me/owner-check`

Dùng file này để hiểu request đi qua dependency nào.

### 3.2 `app/api/dependencies/permissions.py`

File này nối FastAPI với policy layer.
Nó chứa `permission_guard()`.

### 3.3 `app/policies/access.py`

Đây là file quyết định allow/deny.
Nó chứa logic check quyền chính.

### 3.4 `app/api/dependencies/tenant.py`

File này lấy tenant hiện tại từ user.

### 3.5 `app/repositories/permission_repository.py`

File này đọc permission của role từ DB.

### 3.6 `app/seeds/initial.py`

File này tạo dữ liệu dev để test nhanh.

---

## 4. Bắt đầu từ router auth

Hãy nhìn route đơn giản nhất trước.

### Demo 1 — route chỉ cần auth

```python
from fastapi import APIRouter
from app.api.dependencies.auth import CurrentUserDep
from app.schemas.user import UserPublic

auth_router = APIRouter(prefix="/auth", tags=["auth"])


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

### Ý nghĩa

- `CurrentUserDep` sẽ đọc access token từ header
- dependency auth sẽ lấy user hiện tại
- route chỉ nhận `current_user` đã xác thực
- route không cần biết token decode thế nào

### Bạn cần nhớ

Router không tự decode token.
Router chỉ khai báo dependency.

---

## 5. Router cần quyền thì làm gì

Khi endpoint cần quyền, ta thêm `permission_guard()`.

### Demo 2 — route cần quyền

```python
from fastapi import APIRouter, Depends
from app.api.dependencies.auth import CurrentUserDep
from app.api.dependencies.permissions import permission_guard

listing_router = APIRouter(prefix="/listings", tags=["listings"])


@listing_router.get("")
def list_listings(current_user=Depends(permission_guard("listing", "read"))):
    return {"message": f"listing read granted for {current_user.email}"}
```

### Ý nghĩa từng phần

- `permission_guard("listing", "read")`
  - yêu cầu quyền `listing.read`
- nếu user không có quyền này → dependency chặn luôn
- nếu user có quyền → route chạy tiếp
- route nhận lại `current_user`

### Luồng thực tế

1. Request vào `/listings`
2. FastAPI chạy `permission_guard("listing", "read")`
3. `permission_guard()` gọi `require_permission()`
4. `require_permission()` gọi `evaluate_policy()`
5. nếu đủ quyền → route trả message
6. nếu thiếu quyền → trả `403`

---

## 6. `permission_guard()` hoạt động ra sao

Mở file `app/api/dependencies/permissions.py`.

### Code chính

```python
from typing import Annotated, Callable
from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.models.user import User
from app.policies.access import can_access, require_permission
from app.repositories.permission_repository import PermissionDatabaseService, build_permission_db

PermissionDbDep = Annotated[PermissionDatabaseService, Depends(build_permission_db)]


def permission_guard(resource: str, action: str) -> Callable[[PermissionDbDep, CurrentUserDep], User]:
    async def _guard(permission_db: PermissionDbDep, current_user: CurrentUserDep) -> User:
        require_permission(
            permission_db,
            user=current_user,
            resource=resource,
            action=action,
            tenant_id=current_user.tenant_id,
        )
        return current_user

    return _guard
```

### Dễ hiểu hơn

`permission_guard()` là một hàm tạo dependency.

Nó làm 3 việc:

1. lấy `permission_db`
2. lấy `current_user`
3. gọi `require_permission()` để kiểm tra quyền

Nếu không đủ quyền thì ném lỗi.
Nếu đủ quyền thì trả lại `current_user` cho route.

---

## 7. `require_permission()` làm gì

Đây là lớp bọc để nếu không đủ quyền thì raise lỗi ngay.

### Ý tưởng

```python
def require_permission(permission_db, *, user, resource, action, tenant_id=None):
    if user is None:
        raise AuthenticationError("Missing authenticated user")

    decision = evaluate_policy(
        permission_db,
        AccessContext(user=user, resource=resource, action=action, tenant_id=tenant_id),
    )

    if not decision.allowed:
        raise PermissionDeniedError(decision.reason or "Not enough permissions")
```

### Ý nghĩa

- nếu chưa có user → lỗi `401`
- nếu có user nhưng không đủ quyền → lỗi `403`
- nếu đủ quyền → không làm gì, để route chạy tiếp

---

## 8. `evaluate_policy()` là lõi quyết định quyền

Mở file `app/policies/access.py`.

### Code chính

```python
@dataclass(frozen=True)
class AccessContext:
    user: User
    resource: str
    action: str
    tenant_id: int | None = None


def evaluate_policy(permission_db: PermissionDatabaseService, context: AccessContext) -> PolicyDecision:
    user = context.user
    if user is None:
        return PolicyDecision(False, "Unauthenticated")

    if not _is_tenant_scoped(user, context.tenant_id):
        return PolicyDecision(False, "Tenant scope mismatch")

    role_code = _user_role_code(user)
    if role_code in {"SUPER_ADMIN", "TENANT_ADMIN"}:
        return PolicyDecision(True)

    permission_codes = _user_permission_codes(permission_db, user)
    required_code = _required_permission(context)
    if required_code in permission_codes:
        return PolicyDecision(True)

    role_scope_permissions = MVP_ROLE_PERMISSION_MAP.get(role_code or "", set())
    if required_code in role_scope_permissions:
        return PolicyDecision(True)

    if "*" in permission_codes:
        return PolicyDecision(True)

    return PolicyDecision(False, f"Missing permission: {required_code}")
```

### Đọc theo thứ tự

`evaluate_policy()` đi từ trên xuống như sau:

#### Bước 1 — có user chưa?

Nếu không có user → không xét tiếp → deny.

#### Bước 2 — tenant có khớp không?

Nếu tenant sai → deny.

#### Bước 3 — role có phải role đặc biệt không?

- `SUPER_ADMIN` → cho qua
- `TENANT_ADMIN` → cho qua

#### Bước 4 — permission trong DB có đúng không?

Ví dụ cần `listing.read`, nếu role có permission đó thì cho qua.

#### Bước 5 — role map MVP có cho phép không?

Nếu role nằm trong `MVP_ROLE_PERMISSION_MAP` và có quyền đó → cho qua.

#### Bước 6 — wildcard có không?

Nếu role có `*` → cho qua.

#### Bước 7 — không có gì đúng thì deny

Trả `Missing permission: ...`

---

## 9. `MVP_ROLE_PERMISSION_MAP` là gì

Trong file `app/policies/access.py` có:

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
        "policy.read",
        "policy.create",
        "policy.update",
        "policy.delete",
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

Đây là quyền mặc định cho MVP.

Nó giúp code không phải suy luận quá nhiều.
Nếu role là `BROKER` thì mặc định biết họ được phép gì.

---

## 10. Tenant được lấy ở đâu

Mở `app/api/dependencies/tenant.py`.

### Code chính

```python
from fastapi import Depends

from app.api.dependencies.auth import CurrentUserDep
from app.core.security import AuthenticationError, PermissionDeniedError
from app.models.user import User


async def resolve_tenant_id(current_user: CurrentUserDep) -> int:
    tenant_id = current_user.tenant_id
    if tenant_id is None:
        raise AuthenticationError("Missing tenant context")
    return tenant_id


TenantIdDep = Annotated[int, Depends(resolve_tenant_id)]
```

### Ý nghĩa

- tenant_id được lấy từ `current_user`
- không cần frontend gửi tenant id thủ công
- nếu user không có tenant → lỗi

### Khi nào dùng

Khi endpoint hoặc service cần biết tenant hiện tại.

---

## 11. Ownership check là gì

Một số resource không chỉ cần role/permission mà còn cần check “có phải của chính user này không”.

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

### Demo trong router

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
    from app.policies.access import can_access_own_resource

    if not can_access_own_resource(current_user=current_user, owner_user_id=owner_user_id):
        raise PermissionDeniedError("Not enough permissions")
    return {"message": f"ownership granted for {current_user.email}"}
```

---

## 12. Repository permission làm gì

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

File này đi lấy permission thật từ DB.
Policy layer dùng nó để biết role hiện tại có quyền gì.

---

## 13. Seed chạy thế nào

Mở `app/seeds/initial.py`.

### Flow seed

1. Tạo tenant demo
2. Tạo role
3. Tạo permission
4. Gắn role_permission
5. Tạo user mẫu

### Tại sao cần

Để bạn đăng nhập vào app và test ngay:
- permission check
- ownership check
- tenant scope

---

## 14. Router demo nên đọc thế nào

### `/auth/me`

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

Chỉ cần auth.

### `/auth/me/permission-check`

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

Cần quyền.

### `/auth/me/owner-check`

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
    from app.policies.access import can_access_own_resource

    if not can_access_own_resource(current_user=current_user, owner_user_id=owner_user_id):
        raise PermissionDeniedError("Not enough permissions")
    return {"message": f"ownership granted for {current_user.email}"}
```

Cần ownership.

---

## 15. Router module khác đọc thế nào

### `app/api/routers/listing.py`

```python
@listing_router.get("")
def list_listings(current_user=Depends(permission_guard("listing", "read"))):
    return {"message": f"listing read granted for {current_user.email}"}
```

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

### Ý nghĩa chung

Cùng một pattern:
- router khai báo `permission_guard(resource, action)`
- dependency tự kiểm tra quyền
- route chỉ chạy nếu được phép

---

## 16. Nếu muốn nhớ rất nhanh thì nhớ công thức này

- `CurrentUserDep` → lấy user
- `TenantIdDep` → lấy tenant
- `permission_guard()` → chặn quyền
- `evaluate_policy()` → quyết định allow/deny
- `can_access_own_resource()` → check ownership
- `seed` → tạo dữ liệu để test

### Công thức ngắn

> **Router → auth dependency → permission dependency → policy layer → response**

---

## 17. Kết luận

Nếu bạn cần đọc lại TASK 2.2 sau này, chỉ cần nhớ:

- `auth.py` cho route demo
- `permissions.py` cho dependency quyền
- `tenant.py` cho tenant context
- `access.py` cho logic quyết định quyền
- `permission_repository.py` cho dữ liệu permission
- `initial.py` cho seed dữ liệu

Đây là toàn bộ flow của TASK 2.2 theo cách đơn giản và dễ đọc nhất.
