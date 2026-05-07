from fastapi import FastAPI

from app.api.v1.api import api_router
from app.core.config import settings
from app.core.lifespan import lifespan

app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(api_router, prefix=settings.api_v1_prefix)
