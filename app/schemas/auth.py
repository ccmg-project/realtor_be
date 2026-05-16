"""Authentication request/response schemas."""
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., description="User email used to authenticate")
    password: str = Field(..., min_length=8, description="Plain-text password")


class RegisterRequest(BaseModel):
    email: EmailStr = Field(..., description="Email used to create the account")
    password: str = Field(..., min_length=8, description="Plain-text password")
    full_name: str = Field(..., min_length=2, description="Display name for the account")


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., description="Refresh token issued at login")


class LogoutRequest(BaseModel):
    refresh_token: str = Field(..., description="Refresh token to revoke")


class PermissionOut(BaseModel):
    code: str
    resource: str
    action: str


class AuthUserOut(BaseModel):
    id: int
    tenant_id: int | None = None
    email: EmailStr
    full_name: str
    role_code: str | None = None
    status: str
    permissions: list[PermissionOut] = []


class RegisterResponse(BaseModel):
    user: AuthUserOut
    message: str = "Account created successfully."


class LoginResponse(BaseModel):
    user: AuthUserOut
    tokens: TokenPair
