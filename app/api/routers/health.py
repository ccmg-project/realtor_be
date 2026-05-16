from fastapi import APIRouter

from app.core.responses import BaseResponse

health_router = APIRouter(tags=["health"])


@health_router.get("/health", response_model=BaseResponse[dict[str, str]], summary="Health check")
def health_check() -> BaseResponse[dict[str, str]]:
    return BaseResponse(data={"status": "ok"})
