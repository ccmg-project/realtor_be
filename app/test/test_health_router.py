from __future__ import annotations

from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from app.api.api import api_router
from fastapi import FastAPI
from app.core.config import Settings

def build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(api_router, prefix="/api/v1")
    return app

client = TestClient(build_app())

def test_health_check_all_ok():
    """Test health check when all systems are healthy."""
    mock_settings = Settings(
        app_name="Test App",
        app_version="1.0.0",
        jwt_secret_key="secretkey_secretkey_secretkey_secretkey",
        gemini_api_key="gemini_key",
        database_url="postgresql://user:pass@localhost/db",
        qdrant_url="http://localhost:6333",
        qdrant_api_key="qdrant_key",
        mail_user="mail_user",
    )

    with patch("app.api.routers.health.get_settings", return_value=mock_settings), \
         patch("app.database.session.SessionLocal") as mock_session_local, \
         patch("qdrant_client.QdrantClient") as mock_qdrant_client:
        
        # Mock Postgres
        mock_db = MagicMock()
        mock_session_local.return_value = mock_db
        
        # Mock Qdrant
        mock_qdrant = MagicMock()
        mock_qdrant.get_collections.return_value = MagicMock(collections=[])
        mock_qdrant_client.return_value = mock_qdrant

        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["components"]["postgres"]["status"] == "ok"
        assert data["components"]["qdrant"]["status"] == "ok"
        assert data["components"]["config"]["status"] == "ok"


def test_health_check_postgres_error():
    """Test health check when Postgres connection fails."""
    mock_settings = Settings(
        app_name="Test App",
        app_version="1.0.0",
        jwt_secret_key="secretkey_secretkey_secretkey_secretkey",
        gemini_api_key="gemini_key",
        database_url="postgresql://user:pass@localhost/db",
        qdrant_url="http://localhost:6333",
        qdrant_api_key="qdrant_key",
        mail_user="mail_user",
    )

    with patch("app.api.routers.health.get_settings", return_value=mock_settings), \
         patch("app.database.session.SessionLocal", side_effect=Exception("DB connection timed out")), \
         patch("qdrant_client.QdrantClient") as mock_qdrant_client:
        
        # Mock Qdrant
        mock_qdrant = MagicMock()
        mock_qdrant.get_collections.return_value = MagicMock(collections=[])
        mock_qdrant_client.return_value = mock_qdrant

        response = client.get("/api/v1/health")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "error"
        assert data["components"]["postgres"]["status"] == "error"
        assert "DB connection timed out" in data["components"]["postgres"]["detail"]
        assert data["components"]["qdrant"]["status"] == "ok"
        assert data["components"]["config"]["status"] == "ok"


def test_health_check_qdrant_error():
    """Test health check when Qdrant connection fails."""
    mock_settings = Settings(
        app_name="Test App",
        app_version="1.0.0",
        jwt_secret_key="secretkey_secretkey_secretkey_secretkey",
        gemini_api_key="gemini_key",
        database_url="postgresql://user:pass@localhost/db",
        qdrant_url="http://localhost:6333",
        qdrant_api_key="qdrant_key",
        mail_user="mail_user",
    )

    with patch("app.api.routers.health.get_settings", return_value=mock_settings), \
         patch("app.database.session.SessionLocal") as mock_session_local, \
         patch("qdrant_client.QdrantClient", side_effect=Exception("Qdrant connection refused")):
        
        # Mock Postgres
        mock_db = MagicMock()
        mock_session_local.return_value = mock_db

        response = client.get("/api/v1/health")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "error"
        assert data["components"]["postgres"]["status"] == "ok"
        assert data["components"]["qdrant"]["status"] == "error"
        assert "Qdrant connection refused" in data["components"]["qdrant"]["detail"]
        assert data["components"]["config"]["status"] == "ok"


def test_health_check_missing_required_config():
    """Test health check when required configurations are missing."""
    mock_settings = Settings(
        app_name="Test App",
        app_version="1.0.0",
        jwt_secret_key="",  # Missing required
        gemini_api_key="gemini_key",
        database_url="postgresql://user:pass@localhost/db",
        qdrant_url="http://localhost:6333",
        qdrant_api_key="qdrant_key",
        mail_user="mail_user",
    )

    with patch("app.api.routers.health.get_settings", return_value=mock_settings), \
         patch("app.database.session.SessionLocal") as mock_session_local, \
         patch("qdrant_client.QdrantClient") as mock_qdrant_client:
        
        # Mock Postgres
        mock_db = MagicMock()
        mock_session_local.return_value = mock_db
        
        # Mock Qdrant
        mock_qdrant = MagicMock()
        mock_qdrant.get_collections.return_value = MagicMock(collections=[])
        mock_qdrant_client.return_value = mock_qdrant

        response = client.get("/api/v1/health")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "error"
        assert data["components"]["config"]["status"] == "error"
        assert "jwt_secret_key" in data["components"]["config"]["detail"]


def test_health_check_missing_optional_config():
    """Test health check when optional configurations are missing (Degraded status)."""
    mock_settings = Settings(
        app_name="Test App",
        app_version="1.0.0",
        jwt_secret_key="secretkey_secretkey_secretkey_secretkey",
        gemini_api_key="gemini_key",
        database_url="postgresql://user:pass@localhost/db",
        qdrant_url="",  # Missing optional
        qdrant_api_key="qdrant_key",
        mail_user="",   # Missing optional
    )

    with patch("app.api.routers.health.get_settings", return_value=mock_settings), \
         patch("app.database.session.SessionLocal") as mock_session_local:
        
        # Mock Postgres
        mock_db = MagicMock()
        mock_session_local.return_value = mock_db

        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["components"]["config"]["status"] == "degraded"
        assert "qdrant_url" in data["components"]["config"]["detail"]
        assert "mail_user" in data["components"]["config"]["detail"]
        assert data["components"]["qdrant"]["status"] == "degraded"
        assert data["components"]["qdrant"]["detail"] == "qdrant_url not configured"
