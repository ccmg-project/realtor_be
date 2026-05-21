from fastapi import APIRouter

from app.api.routers.auth import auth_router
from app.api.routers.chat import chat_router
from app.api.routers.client import client_router
from app.api.routers.health import health_router
from app.api.routers.listing import listing_router
from app.api.routers.role import role_router
from app.api.routers.search import search_router
from app.api.routers.user import user_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router)
api_router.include_router(user_router)
api_router.include_router(role_router)
api_router.include_router(listing_router)
api_router.include_router(client_router)
api_router.include_router(search_router)
api_router.include_router(chat_router)
