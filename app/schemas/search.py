"""Search schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SearchFilters(BaseModel):
    """Structured filters that can be queried directly against Listing fields.

    In Epic 5, LLM output should be normalized into this shape before querying.
    """

    status: str | None = None
    listing_type: str | None = None
    property_type: str | None = None
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    min_area: float | None = Field(default=None, ge=0)
    max_area: float | None = Field(default=None, ge=0)
    location_json: dict[str, str] | None = None
    tag: str | None = None
    min_front: float | None = Field(default=None, ge=0)
    max_front: float | None = Field(default=None, ge=0)
    min_room: int | None = Field(default=None, ge=0)
    max_room: int | None = Field(default=None, ge=0)
    min_toilet: int | None = Field(default=None, ge=0)
    max_toilet: int | None = Field(default=None, ge=0)
    min_floor: int | None = Field(default=None, ge=0)
    max_floor: int | None = Field(default=None, ge=0)
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    sort_by: Literal["created_at", "updated_at", "price", "area"] = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"


    @model_validator(mode="after")
    def _validate_ranges(self) -> "SearchFilters":
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price cannot be greater than max_price")
        if self.min_area is not None and self.max_area is not None and self.min_area > self.max_area:
            raise ValueError("min_area cannot be greater than max_area")
        if self.min_front is not None and self.max_front is not None and self.min_front > self.max_front:
            raise ValueError("min_front cannot be greater than max_front")
        if self.min_room is not None and self.max_room is not None and self.min_room > self.max_room:
            raise ValueError("min_room cannot be greater than max_room")
        if self.min_toilet is not None and self.max_toilet is not None and self.min_toilet > self.max_toilet:
            raise ValueError("min_toilet cannot be greater than max_toilet")
        if self.min_floor is not None and self.max_floor is not None and self.min_floor > self.max_floor:
            raise ValueError("min_floor cannot be greater than max_floor")
        return self


class SearchRequest(SearchFilters):
    query_text: str = Field(default="", max_length=2000)
    client_id: int | None = None
    session_id: int | None = None
    intent: str | None = Field(default=None, max_length=100)


class SearchResultItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    title: str
    price: float
    area: float
    listing_type: str
    property_type: str
    status: str
    address_text: str | None = None
    location_json: dict[str, Any] = Field(default_factory=dict)
    attributes: dict[str, Any] = Field(default_factory=dict)
    media: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None


class SearchResult(BaseModel):
    items: list[SearchResultItem]
    total: int
    limit: int
    offset: int
    query_text: str
    search_query_id: int | None = None
    applied_filters: dict[str, Any] = Field(default_factory=dict)


class SearchFeedbackRequest(BaseModel):
    search_query_id: int = Field(ge=1)
    listing_id: int | None = Field(default=None, ge=1)
    feedback_type: Literal["click", "save", "dismiss", "not_relevant"]


class SearchFeedbackResult(BaseModel):
    saved: int


class SearchQueryHistoryItem(BaseModel):
    id: int
    tenant_id: int
    broker_user_id: int
    query_text: str
    parsed_filters: dict[str, Any]
    intent: str | None = None
    client_id: int | None = None
    session_id: int | None = None
    created_at: datetime


class SearchQueryHistoryResult(BaseModel):
    items: list[SearchQueryHistoryItem]
    total: int
    limit: int
    offset: int
