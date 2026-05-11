"""Tenant-related FastAPI dependencies."""
from __future__ import annotations

from typing import Annotated

# Placeholder for tenant injection / tenant resolution.
# Add tenant resolver here when tenant-scoped endpoints are introduced.

TenantIdDep = Annotated[int | None, None]
