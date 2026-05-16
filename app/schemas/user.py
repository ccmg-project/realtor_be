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
    tenant_id: int | None = None
    status: str
    role_id: int | None = None
    role_code: str | None = None
