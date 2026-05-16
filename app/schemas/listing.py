"""Listing schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ListingBase(BaseModel):
    title: str = Field(..., max_length=255)
    description: str | None = None
    price: float = Field(default=0.0, ge=0)
    area: float = Field(default=0.0, ge=0)
    listing_type: str = Field(..., max_length=50)
    property_type: str = Field(..., max_length=100)
    status: Literal["active", "draft", "inactive"] = Field(default="draft")
    address_text: str | None = None


class ListingCreate(ListingBase):
    location_json: dict[str, Any] = Field(default_factory=dict)
    geo: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)
    media: list[dict[str, Any]] = Field(default_factory=list)


class ListingUpdate(BaseModel):
    title: str | None = Field(None, max_length=255)
    description: str | None = None
    price: float | None = Field(default=None, ge=0)
    area: float | None = Field(default=None, ge=0)
    listing_type: str | None = Field(None, max_length=50)
    property_type: str | None = Field(None, max_length=100)
    status: Literal["active", "draft", "inactive"] | None = None
    address_text: str | None = None
    location_json: dict[str, Any] | None = None
    geo: dict[str, Any] | None = None
    tags: list[str] | None = None
    attributes: dict[str, Any] | None = None
    media: list[dict[str, Any]] | None = None


class ListingStatusUpdate(BaseModel):
    status: Literal["active", "draft", "inactive"]


class ListingResponse(ListingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    created_by: int | None = None
    updated_by: int | None = None
    owner_user_id: int | None = None
    location_json: dict[str, Any] = Field(default_factory=dict)
    geo: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)
    media: list[dict[str, Any]] = Field(default_factory=list)
    source_type: str = Field(..., max_length=50)
    source_ref: str | None = None
    view_count: int
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None


class ListingListResponse(BaseModel):
    items: list[ListingResponse]
    total: int
    limit: int
    offset: int


class ListingListFilters(BaseModel):
    status: str | None = None
    keyword: str | None = None
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    min_area: float | None = Field(default=None, ge=0)
    max_area: float | None = Field(default=None, ge=0)
    property_type: str | None = None
    listing_type: str | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
