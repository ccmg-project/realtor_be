"""Password reset request/response schemas."""
from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, SecretStr, model_validator


class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(..., description="Email used to request a password reset")


class ForgotPasswordResponse(BaseModel):
    message: str = "If the account exists, a password reset email has been sent."


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=16, description="Password reset token from email link")
    new_password: SecretStr = Field(..., min_length=8, description="New account password")


class ResetPasswordResponse(BaseModel):
    message: str = "Password has been reset successfully."


class ChangePasswordRequest(BaseModel):
    current_password: SecretStr = Field(..., min_length=8, description="Current account password")
    new_password: SecretStr = Field(..., min_length=8, description="New account password")

    @model_validator(mode="after")
    def passwords_must_differ(self) -> "ChangePasswordRequest":
        if self.current_password.get_secret_value() == self.new_password.get_secret_value():
            raise ValueError("New password must be different from the current password")
        return self


class ChangePasswordResponse(BaseModel):
    message: str = "Password changed successfully."
