from fastapi import APIRouter

health_router = APIRouter(tags=["health"])


@health_router.get("/health", summary="Health check")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
