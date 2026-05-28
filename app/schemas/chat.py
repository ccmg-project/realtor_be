"""Chat schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatSessionCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    client_id: int | None = Field(default=None, ge=1)
    context_json: dict[str, Any] = Field(default_factory=dict)


class ChatSessionUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    client_id: int | None = Field(default=None, ge=1)



class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    broker_user_id: int
    client_id: int | None = None
    title: str | None = None
    status: str
    summary_text: dict[str, Any] | None = None
    aggregated_memory: dict[str, Any] | None = None
    context_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class ChatSessionListResponse(BaseModel):
    items: list[ChatSessionResponse]
    total: int
    limit: int
    offset: int


class ChatMessageCreate(BaseModel):
    session_id: int = Field(ge=1)
    content: str = Field(..., min_length=1, max_length=12000)
    message_type: Literal["text"] = "text"
    meta_data: dict[str, Any] = Field(default_factory=dict)
    stream: bool = Field(default=False)


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    sender_type: str
    sender_user_id: int | None = None
    message_type: str
    content: str
    meta_data: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ChatMessageListResponse(BaseModel):
    items: list[ChatMessageResponse]
    total: int


class ChatExchangeRequest(BaseModel):
    session_id: int = Field(ge=1)
    content: str = Field(..., min_length=1, max_length=12000)
    message_type: Literal["text"] = "text"
    meta_data: dict[str, Any] = Field(default_factory=dict)


class ChatExchangeResponse(BaseModel):
    session: ChatSessionResponse
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    response_text: str
    trace_meta: dict[str, Any] = Field(default_factory=dict)
