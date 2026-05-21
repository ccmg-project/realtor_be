"""FastAPI request-response logging middleware."""
from __future__ import annotations

import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logger import logger


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log HTTP request status codes, client IPs, paths, methods, and process durations."""

    async def dispatch(self, request: Request, call_next):
        start_time = time.perf_counter()

        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        method = request.method

        logger.info("[Request] START: %s %s - Client IP: %s", method, path, client_ip)

        try:
            response = await call_next(request)
            process_time = time.perf_counter() - start_time
            logger.info(
                "[Request] END: %s %s - Status: %s - Process Time: %.3fs",
                method,
                path,
                response.status_code,
                process_time,
            )
            return response
        except Exception as e:
            process_time = time.perf_counter() - start_time
            logger.exception(
                "[Request] FAILED: %s %s - Process Time: %.3fs - Error: %s",
                method,
                path,
                process_time,
                str(e),
                exc_info=e,
            )
            raise
