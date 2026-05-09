"""Authentication request/response schemas."""
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., description="User email used to authenticate")
    password: str = Field(..., min_length=8, description="Plain-text password")


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., description="Refresh token issued at login")


class LogoutRequest(BaseModel):
    refresh_token: str = Field(..., description="Refresh token to revoke")


class AuthUserOut(BaseModel):
    id: int
    tenant_id: int | None = None
    email: EmailStr
    full_name: str
    role_code: str | None = None
    status: str


class LoginResponse(BaseModel):
    user: AuthUserOut
    tokens: TokenPair
