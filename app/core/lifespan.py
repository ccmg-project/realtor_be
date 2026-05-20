"""Application lifecycle management."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.core.logger import logger
from app.orchestrator.memory.mem0_service import Mem0Service


@asynccontextmanager
async def lifespan(app: FastAPI):
    _ = app
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    logger.info("Debug mode: %s", settings.debug)

    logger.info("Pre-loading Mem0Service (Embedding Model & VectorDB connection)...")
    try:
        Mem0Service()
        logger.info("Mem0Service pre-loaded successfully.")
    except Exception as e:
        logger.error("Failed to pre-load Mem0Service: %s", e)

    yield
    logger.info("Shutting down application")
