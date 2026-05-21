"""User schemas used across auth and API responses."""
from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    email: EmailStr
    phone: str | None = None
    full_name: str


class UserProfile(UserBase):
    id: int
    tenant_id: int | None = None
    status: str = Field(default="active")
    role_id: int | None = None
    role_code: str | None = None


class UserPublic(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    phone: str | None = None
    tenant_id: int | None = None
    status: str
    role_id: int | None = None
    role_code: str | None = None


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    phone: str | None = None
    role_id: int | None = None
    status: str = "active"


class UserUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    role_id: int | None = None
    status: str | None = None


class UserListResponse(BaseModel):
    items: list[UserPublic]
    total: int
    limit: int
    offset: int


class UserImportItem(BaseModel):
    email: EmailStr
    full_name: str
    phone: str | None = None
    password: str
    role_code: str | None = None
    status: str = "active"


class UserImportRowResult(BaseModel):
    index: int
    email: str | None
    status: str  # 'created', 'updated', 'skipped', 'failed'
    user_id: int | None = None
    message: str | None = None


class UserImportResponse(BaseModel):
    total_rows: int
    success_rows: int
    failed_rows: int
    skipped_rows: int
    results: list[UserImportRowResult]
