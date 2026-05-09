from fastapi import APIRouter

from app.api.routers.auth import auth_router
from app.api.routers.health import health_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router)
