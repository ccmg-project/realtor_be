"""Password reset request/response schemas."""
from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, SecretStr


class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(..., description="Email used to request a password reset")


class ForgotPasswordResponse(BaseModel):
    message: str = "If the account exists, a password reset email has been sent."


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=16, description="Password reset token from email link")
    new_password: SecretStr = Field(..., min_length=8, description="New account password")


class ResetPasswordResponse(BaseModel):
    message: str = "Password has been reset successfully."
