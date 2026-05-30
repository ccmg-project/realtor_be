"""Role schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RolePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int | None = None
    code: str
    name: str
    description: str | None = None
    is_system: bool
    created_at: datetime
    updated_at: datetime


class PermissionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    resource: str
    action: str
    description: str | None = None


class RoleWithPermissions(RolePublic):
    permissions: list[PermissionPublic] = []


class PermissionResourcePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    key: str
    actions: list[str]
