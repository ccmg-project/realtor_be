"""Health check endpoint — kiểm tra PostgreSQL, Qdrant và các cấu hình bắt buộc."""
from __future__ import annotations

import time
from typing import Literal

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.logger import logger

health_router = APIRouter(tags=["health"])


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

class ComponentStatus(BaseModel):
    status: Literal["ok", "degraded", "error"]
    latency_ms: float | None = None
    detail: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "error"]
    version: str
    components: dict[str, ComponentStatus]


# ---------------------------------------------------------------------------
# Checker helpers
# ---------------------------------------------------------------------------

def _check_postgres() -> ComponentStatus:
    """Thực hiện SELECT 1 để kiểm tra kết nối PostgreSQL."""
    t0 = time.perf_counter()
    try:
        from sqlalchemy import text
        from app.database.session import SessionLocal

        session = SessionLocal()
        try:
            session.execute(text("SELECT 1"))
        finally:
            session.close()

        latency = (time.perf_counter() - t0) * 1000
        return ComponentStatus(status="ok", latency_ms=round(latency, 2))
    except Exception as exc:
        latency = (time.perf_counter() - t0) * 1000
        logger.warning("[HealthCheck] PostgreSQL error: %s", exc)
        return ComponentStatus(status="error", latency_ms=round(latency, 2), detail=str(exc))


def _check_qdrant() -> ComponentStatus:
    """Gọi get_collections() để kiểm tra kết nối Qdrant."""
    settings = get_settings()
    if not settings.qdrant_url:
        return ComponentStatus(status="degraded", detail="qdrant_url not configured")

    t0 = time.perf_counter()
    try:
        from qdrant_client import QdrantClient

        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
            timeout=5,
        )
        collections = client.get_collections()
        latency = (time.perf_counter() - t0) * 1000
        return ComponentStatus(
            status="ok",
            latency_ms=round(latency, 2),
            detail=f"{len(collections.collections)} collection(s)",
        )
    except Exception as exc:
        latency = (time.perf_counter() - t0) * 1000
        logger.warning("[HealthCheck] Qdrant error: %s", exc)
        return ComponentStatus(status="error", latency_ms=round(latency, 2), detail=str(exc))


def _check_config() -> ComponentStatus:
    """Kiểm tra các biến cấu hình quan trọng."""
    settings = get_settings()
    missing: list[str] = []

    if not settings.jwt_secret_key:
        missing.append("jwt_secret_key")
    if not settings.gemini_api_key:
        missing.append("gemini_api_key")
    if not settings.database_url:
        missing.append("database_url")

    degraded: list[str] = []
    if not settings.qdrant_url:
        degraded.append("qdrant_url (semantic search disabled)")
    if not settings.mail_user:
        degraded.append("mail_user (email sending disabled)")

    if missing:
        return ComponentStatus(
            status="error",
            detail=f"Missing required config: {', '.join(missing)}",
        )
    if degraded:
        return ComponentStatus(
            status="degraded",
            detail=f"Optional config not set: {'; '.join(degraded)}",
        )
    return ComponentStatus(status="ok")


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@health_router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check — kiểm tra trạng thái tất cả các dịch vụ",
    description=(
        "Trả về trạng thái của PostgreSQL, Qdrant và các biến cấu hình bắt buộc.\n\n"
        "- **ok**: tất cả các thành phần hoạt động bình thường.\n"
        "- **degraded**: một số tính năng không khả dụng (qdrant, mail) nhưng core vẫn chạy.\n"
        "- **error**: có thành phần bắt buộc bị lỗi — cần kiểm tra ngay.\n\n"
        "HTTP 200 khi ok/degraded, HTTP 503 khi error."
    ),
)
def health_check() -> JSONResponse:
    settings = get_settings()
    components: dict[str, ComponentStatus] = {
        "postgres": _check_postgres(),
        "qdrant": _check_qdrant(),
        "config": _check_config(),
    }

    # Tính overall status
    statuses = {c.status for c in components.values()}
    if "error" in statuses:
        overall = "error"
        http_code = 503
    elif "degraded" in statuses:
        overall = "degraded"
        http_code = 200
    else:
        overall = "ok"
        http_code = 200

    body = HealthResponse(
        status=overall,
        version=settings.app_version,
        components=components,
    )

    logger.info(
        "[HealthCheck] status=%s postgres=%s qdrant=%s config=%s",
        overall,
        components["postgres"].status,
        components["qdrant"].status,
        components["config"].status,
    )

    return JSONResponse(status_code=http_code, content=body.model_dump())
