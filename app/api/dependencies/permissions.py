"""Permission-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.repositories.permission_repository import PermissionDatabaseService, build_permission_db

PermissionDbDep = Annotated[PermissionDatabaseService, Depends(build_permission_db)]
