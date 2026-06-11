"""Client schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

ClientInteractionType = Literal["note", "call", "email", "message", "follow_up"]


class ClientInteractionEvent(BaseModel):
    type: ClientInteractionType
    content: str = Field(..., min_length=1, max_length=5000)
    actor_user_id: int | None = None
    tenant_id: int | None = None
    client_id: int | None = None
    created_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class ClientBase(BaseModel):
    full_name: str = Field(..., max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    customer_type: str = Field(default="buyer", max_length=50)
    goal_type: str = Field(default="buy", max_length=50)
    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    status: Literal["new", "qualified", "contacted", "closed", "archived"] = Field(default="new")
    summary: str | None = None
    preference_json: dict[str, Any] = Field(default_factory=dict)
    interaction_json: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate_budget_range(self) -> "ClientBase":
        if self.budget_min is not None and self.budget_max is not None and self.budget_min > self.budget_max:
            raise ValueError("budget_min cannot be greater than budget_max")
        return self


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    customer_type: str | None = Field(default=None, max_length=50)
    goal_type: str | None = Field(default=None, max_length=50)
    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    status: Literal["new", "qualified", "contacted", "closed", "archived"] | None = None
    summary: str | None = None
    preference_json: dict[str, Any] | None = None
    interaction_json: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _validate_budget_range(self) -> "ClientUpdate":
        if self.budget_min is not None and self.budget_max is not None and self.budget_min > self.budget_max:
            raise ValueError("budget_min cannot be greater than budget_max")
        return self


class ClientResponse(ClientBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    broker_user_id: int
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None


class ClientTimelineResponse(BaseModel):
    events: list[ClientInteractionEvent] = Field(default_factory=list)
    total: int


class ClientListResponse(BaseModel):
    items: list[ClientResponse]
    total: int
    limit: int
    offset: int


class ClientListFilters(BaseModel):
    status: Literal["new", "qualified", "contacted", "closed", "archived"] | None = None
    keyword: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    sort_by: Literal["created_at", "updated_at", "full_name"] = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"


class ClientSentListingResponse(BaseModel):
    id: int
    tenant_id: int
    client_id: int
    listing_id: int
    broker_user_id: int
    message: str | None = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ClientInteractionCreate(BaseModel):
    type: ClientInteractionType
    content: str = Field(..., min_length=1, max_length=5000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ClientListingLinkResponse(BaseModel):
    already_linked: bool
    client_listing_id: int | None = None


class ClientContextResponse(BaseModel):
    id: int
    name: str
    phone: str | None = None
    email: str | None = None
    customer_type: str
    goal_type: str
    budget_min: float | None = None
    budget_max: float | None = None
    budget: str | None = None
    preferred_location: str | None = None
    notes: str | None = None
    summary: str | None = None
    preference_json: dict[str, Any] = Field(default_factory=dict)
    interaction_json: dict[str, Any] = Field(default_factory=dict)
    recent_listings: list[ClientSentListingResponse] = Field(default_factory=list)
