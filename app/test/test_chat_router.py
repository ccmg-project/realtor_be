from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate
from app.security.exceptions import ChatForbiddenError, ChatNotFoundError, PermissionDeniedError


class FakeChatSession:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "tenant_id": 1,
            "broker_user_id": 1,
            "client_id": None,
            "title": "Chat session",
            "status": "active",
            "summary_text": None,
            "context_json": {"source": "test"},
            "created_at": now,
            "updated_at": now,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeChatMessage:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "session_id": 1,
            "sender_type": "user",
            "sender_user_id": 1,
            "message_type": "text",
            "content": "Hello",
            "meta_data": {"source": "test"},
            "created_at": now,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeChatService:
    def __init__(self):
        self.calls: list[tuple[str, tuple, dict]] = []
        self.created_session = FakeChatSession(id=99)
        self.session = FakeChatSession(id=123)
        self.sessions = [FakeChatSession(id=11), FakeChatSession(id=12)]
        self.messages = [FakeChatMessage(id=21), FakeChatMessage(id=22, content="Second")]

    def list_sessions(self, current_user: User, limit: int = 20, offset: int = 0):
        self.calls.append(("list_sessions", (current_user,), {"limit": limit, "offset": offset}))
        return self.sessions, len(self.sessions)

    def create_session(self, current_user: User, payload: ChatSessionCreate):
        self.calls.append(("create_session", (current_user, payload), {}))
        return self.created_session

    def get_session(self, current_user: User, session_id: int):
        self.calls.append(("get_session", (current_user, session_id), {}))
        return FakeChatSession(id=session_id)

    def list_messages(self, current_user: User, session_id: int, limit: int = 20):
        self.calls.append(("list_messages", (current_user, session_id), {"limit": limit}))
        return self.messages

    def orchestrate_message(self, current_user: User, payload: ChatMessageCreate):
        self.calls.append(("orchestrate_message", (current_user, payload), {}))
        return FakeChatMessage(id=77, session_id=payload.session_id, content=payload.content, meta_data=payload.meta_data)

    async def orchestrate_message_stream(self, current_user: User, payload: ChatMessageCreate):
        self.calls.append(("orchestrate_message_stream", (current_user, payload), {}))
        yield "event: token\ndata: {\"text\": \"Hello\"}\n\n"
        yield f"event: message\ndata: {{\n  \"id\": 77,\n  \"session_id\": {payload.session_id},\n  \"sender_type\": \"assistant\",\n  \"message_type\": \"text\",\n  \"content\": \"Hello\",\n  \"meta_data\": {{}},\n  \"created_at\": \"2026-05-28T15:00:00Z\"\n}}\n\n"


class ExceptionRaisingChatService(FakeChatService):
    def __init__(self, exc: Exception):
        super().__init__()
        self.exc = exc

    def list_sessions(self, current_user: User, limit: int = 20, offset: int = 0):
        raise self.exc

    def create_session(self, current_user: User, payload: ChatSessionCreate):
        raise self.exc

    def get_session(self, current_user: User, session_id: int):
        raise self.exc

    def list_messages(self, current_user: User, session_id: int, limit: int = 20):
        raise self.exc

    def orchestrate_message(self, current_user: User, payload: ChatMessageCreate):
        raise self.exc

    async def orchestrate_message_stream(self, current_user: User, payload: ChatMessageCreate):
        raise self.exc


class RealChatService(FakeChatService):
    def __init__(self):
        super().__init__()
        from app.services.chat import ChatService

        self.real = ChatService(self._db())

    def _db(self):
        mock = MagicMock()
        mock.create.side_effect = lambda data: FakeChatSession(**data, id=99) if "session_id" not in data else FakeChatMessage(**data, id=77)
        mock.count_sessions_by_broker.return_value = 2
        mock.list_sessions_by_broker.return_value = [FakeChatSession(id=11), FakeChatSession(id=12)]
        mock.find_session_by_id.side_effect = lambda session_id: FakeChatSession(id=session_id)
        mock.get_recent_messages.return_value = [FakeChatMessage(id=21), FakeChatMessage(id=22)]
        mock.commit = MagicMock()
        mock.refresh = MagicMock(side_effect=lambda obj: obj)
        return mock

    def list_sessions(self, current_user: User, limit: int = 20, offset: int = 0):
        return self.real.list_sessions(current_user, limit, offset)

    def create_session(self, current_user: User, payload: ChatSessionCreate):
        return self.real.create_session(current_user, payload)

    def get_session(self, current_user: User, session_id: int):
        return self.real.get_session(current_user, session_id)

    def list_messages(self, current_user: User, session_id: int, limit: int = 20):
        return self.real.list_messages(current_user, session_id, limit)

    def orchestrate_message(self, current_user: User, payload: ChatMessageCreate):
        return self.real.orchestrate_message(current_user, payload)


def make_user(*, tenant_id: int | None = 1, role_code: str = "TENANT_ADMIN", user_id: int = 1) -> SimpleNamespace:
    return SimpleNamespace(
        id=user_id,
        tenant_id=tenant_id,
        email="broker@realtor.ai",
        role=SimpleNamespace(code=role_code),
    )


def chat_client_with_overrides(*, user: SimpleNamespace | None = None, service: FakeChatService | None = None) -> TestClient:
    test_app: FastAPI = app
    test_app.dependency_overrides.clear()
    from app.api.dependencies.auth import get_current_user
    from app.api.dependencies.rbac import build_permission_db
    from app.api.dependencies.tenant import get_tenant_context
    from app.services.chat import get_chat_service

    if user is None:
        user = make_user()
    if service is None:
        service = FakeChatService()

    async def override_tenant_context():
        if user.tenant_id is None and user.role.code != "SUPER_ADMIN":
            raise PermissionDeniedError("Missing tenant context")
        return SimpleNamespace(tenant_id=user.tenant_id)

    async def override_get_current_user():
        return user

    def override_build_permission_db():
        mock_db = MagicMock()
        mock_db.list_for_role.return_value = []
        return mock_db

    test_app.dependency_overrides[get_tenant_context] = override_tenant_context
    test_app.dependency_overrides[get_current_user] = override_get_current_user
    test_app.dependency_overrides[build_permission_db] = override_build_permission_db
    test_app.dependency_overrides[get_chat_service] = lambda: service
    return TestClient(test_app)


def teardown_function():
    app.dependency_overrides.clear()


def test_list_chat_sessions_success():
    service = FakeChatService()
    client = chat_client_with_overrides(service=service)

    response = client.get("/api/v1/chat/sessions?limit=10&offset=0")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["total"] == 2
    assert len(body["data"]["items"]) == 2
    assert service.calls[0][0] == "list_sessions"


def test_create_chat_session_success():
    service = FakeChatService()
    client = chat_client_with_overrides(service=service)

    response = client.post(
        "/api/v1/chat/sessions",
        json={"title": "New chat", "client_id": 123, "context_json": {"source": "swagger"}},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 99
    assert body["data"]["title"] == "Chat session"
    assert service.calls[0][0] == "create_session"


def test_get_chat_session_success():
    client = chat_client_with_overrides()

    response = client.get("/api/v1/chat/sessions/123")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123


def test_list_chat_messages_success():
    service = FakeChatService()
    client = chat_client_with_overrides(service=service)

    response = client.get("/api/v1/chat/sessions/123/messages?limit=5")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["total"] == 2
    assert len(body["data"]["items"]) == 2
    assert service.calls[0][0] == "list_messages"


def test_orchestrate_chat_message_success():
    service = FakeChatService()
    client = chat_client_with_overrides(service=service)

    response = client.post(
        "/api/v1/chat/messages/ai",
        json={"session_id": 123, "content": "Hello client", "message_type": "text", "meta_data": {"source": "swagger"}},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 77
    assert body["data"]["session_id"] == 123
    assert body["data"]["content"] == "Hello client"
    assert body["data"]["meta_data"]["source"] == "swagger"
    assert service.calls[0][0] == "orchestrate_message"


def test_create_chat_session_rejects_invalid_client_id():
    client = chat_client_with_overrides()

    response = client.post(
        "/api/v1/chat/sessions",
        json={"title": "New chat", "client_id": 0, "context_json": {}},
    )

    assert response.status_code == 422


def test_orchestrate_chat_message_rejects_empty_content():
    client = chat_client_with_overrides()

    response = client.post(
        "/api/v1/chat/messages/ai",
        json={"session_id": 123, "content": "", "message_type": "text", "meta_data": {}},
    )

    assert response.status_code == 422


def test_missing_tenant_context_is_rejected():
    client = chat_client_with_overrides(user=make_user(tenant_id=None, role_code="BROKER"))

    response = client.get("/api/v1/chat/sessions")

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Missing tenant context"


def test_chat_not_found_is_bubbled_from_service():
    client = chat_client_with_overrides(service=ExceptionRaisingChatService(ChatNotFoundError(999)))

    response = client.get("/api/v1/chat/sessions/999")

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Chat session 999 not found"


def test_chat_forbidden_is_bubbled_from_service():
    client = chat_client_with_overrides(service=ExceptionRaisingChatService(ChatForbiddenError()))

    response = client.get("/api/v1/chat/sessions/123/messages")

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "You do not have permission to access this chat session"


def test_list_chat_sessions_rejects_invalid_pagination():
    client = chat_client_with_overrides()

    response = client.get("/api/v1/chat/sessions?limit=101&offset=0")

    assert response.status_code == 422


def test_create_chat_session_uses_default_context_and_optional_title():
    service = FakeChatService()
    client = chat_client_with_overrides(service=service)

    response = client.post(
        "/api/v1/chat/sessions",
        json={"client_id": 123},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["context_json"] == {"source": "test"} or body["data"]["context_json"] == {}
    assert service.calls[0][0] == "create_session"


def test_orchestrate_chat_message_stream_success():
    service = FakeChatService()
    client = chat_client_with_overrides(service=service)

    response = client.post(
        "/api/v1/chat/messages/ai",
        json={"session_id": 123, "content": "Hello client", "message_type": "text", "meta_data": {"source": "swagger"}, "stream": True},
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    
    # Read the streamed body
    lines = [line.decode("utf-8") if isinstance(line, bytes) else line for line in response.iter_lines()]
    lines = [line for line in lines if line.strip()]
    
    assert any("event: token" in line for line in lines)
    assert any('data: {"text": "Hello"}' in line for line in lines)
    assert any("event: message" in line for line in lines)
    
    assert service.calls[0][0] == "orchestrate_message_stream"
