"""Listing schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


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
    keyword: str | None = None # note phần này đang chưa biết làm gì
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    min_area: float | None = Field(default=None, ge=0)
    max_area: float | None = Field(default=None, ge=0)
    property_type: str | None = None
    listing_type: str | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    sort_by: Literal["created_at", "updated_at", "price", "area", "title", "view_count"] = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"


class ListingImportItem(BaseModel):
    source_ref: str | int | None = None
    title: str = Field(..., max_length=255)
    description: str | None = None
    price: float = Field(default=0.0, ge=0)
    area: float = Field(default=0.0, ge=0)
    listing_type: str = Field(..., max_length=50)
    property_type: str = Field(..., max_length=100)
    status: Literal["active", "draft", "inactive", "sold", "rented"] = Field(default="draft")
    address_text: str | None = None
    location_json: dict[str, Any] = Field(default_factory=dict)
    geo: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)
    media: list[dict[str, Any]] = Field(default_factory=list)
    owner_user_id: int | None = None
    created_by: int | None = None
    updated_by: int | None = None


class ListingImportRequest(BaseModel):
    source_type: str = Field(default="crawl", max_length=50)
    replace_existing: bool = Field(default=False)
    items: list[ListingImportItem] = Field(default_factory=list)
    raw_items: list[dict[str, Any]] = Field(default_factory=list)

    @model_validator(mode="after")
    def _require_items_or_raw_items(self) -> "ListingImportRequest":
        if not self.items and not self.raw_items:
            raise ValueError("Either items or raw_items must be provided")
        return self


class ListingImportRowResult(BaseModel):
    index: int
    source_ref: str | int | None = None
    title: str | None = None
    status: Literal["created", "updated", "skipped", "failed"]
    listing_id: int | None = None
    message: str | None = None


class ImportJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    created_by: int | None = None
    source_type: str
    file_url: str | None = None
    status: str
    total_rows: int
    success_rows: int
    failed_rows: int
    result_json: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class ListingImportResponse(BaseModel):
    job: ImportJobResponse
    total_rows: int
    success_rows: int
    failed_rows: int
    skipped_rows: int
    results: list[ListingImportRowResult]


class ListingExcelImportRequest(BaseModel):
    source_type: str = Field(default="crawl", max_length=50)
    replace_existing: bool = Field(default=False)
    sheet_name: str | None = None
