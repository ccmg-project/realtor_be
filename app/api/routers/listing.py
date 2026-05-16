"""Listing API routes."""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.api.dependencies.rbac import permission_guard
from app.api.dependencies.tenant import get_tenant_context
from app.core.responses import BaseResponse
from app.models.user import User
from app.schemas.listing import (
    ImportJobResponse,
    ListingCreate,
    ListingExcelImportRequest,
    ListingImportRequest,
    ListingImportResponse,
    ListingListFilters,
    ListingListResponse,
    ListingResponse,
    ListingStatusUpdate,
    ListingUpdate,
)
from app.services.listing import ListingService, get_listing_service

listing_router = APIRouter(prefix="/listings", tags=["listings"], dependencies=[Depends(get_tenant_context)])


@listing_router.get("", response_model=BaseResponse[ListingListResponse], summary="List listings")
def list_listings(
    current_user: User = Depends(permission_guard("listing", "read")),
    service: ListingService = Depends(get_listing_service),
    filters: ListingListFilters = Depends(),
) -> BaseResponse[ListingListResponse]:
    items, total = service.list_listings(current_user=current_user, **filters.model_dump())
    return BaseResponse[ListingListResponse](
        data=ListingListResponse(items=items, total=total, limit=filters.limit, offset=filters.offset),
    )


@listing_router.post("", response_model=BaseResponse[ListingResponse], summary="Create listing")
def create_listing(
    payload: ListingCreate,
    current_user: User = Depends(permission_guard("listing", "create")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ListingResponse]:
    return BaseResponse(data=service.create_listing(current_user, payload))


@listing_router.post("/import-json", response_model=BaseResponse[ListingImportResponse], summary="Import listings from JSON file")
def import_listings_json(
    payload: ListingImportRequest,
    current_user: User = Depends(permission_guard("listing", "create")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ListingImportResponse]:
    return BaseResponse(data=service.import_listings(current_user, payload))


@listing_router.post("/import-excel", response_model=BaseResponse[ListingImportResponse], summary="Import listings from Excel file")
def import_listings_excel(
    file: UploadFile = File(...),
    source_type: str = Query(default="crawl", max_length=50),
    replace_existing: bool = Query(default=False),
    sheet_name: str | None = Query(default=None),
    current_user: User = Depends(permission_guard("listing", "create")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ListingImportResponse]:
    suffix = Path(file.filename or "crawl-data.xlsx").suffix or ".xlsx"
    tmp_path = Path(tempfile.mkstemp(suffix=suffix)[1])
    try:
        with tmp_path.open("wb") as tmp:
            tmp.write(file.file.read())

        payload = ListingExcelImportRequest(source_type=source_type, replace_existing=replace_existing, sheet_name=sheet_name)
        return BaseResponse(data=service.import_listings_from_excel(current_user, tmp_path, payload))
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except PermissionError:
            pass


@listing_router.get("/{listing_id}", response_model=BaseResponse[ListingResponse], summary="Get listing detail")
def get_listing(
    listing_id: int,
    current_user: User = Depends(permission_guard("listing", "read")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ListingResponse]:
    return BaseResponse(data=service.get_listing(current_user, listing_id))


@listing_router.patch("/{listing_id}", response_model=BaseResponse[ListingResponse], summary="Update listing")
def update_listing(
    listing_id: int,
    payload: ListingUpdate,
    current_user: User = Depends(permission_guard("listing", "update")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ListingResponse]:
    return BaseResponse(data=service.update_listing(current_user, listing_id, payload))


@listing_router.patch("/{listing_id}/status", response_model=BaseResponse[ListingResponse], summary="Update listing status")
def update_listing_status(
    listing_id: int,
    payload: ListingStatusUpdate,
    current_user: User = Depends(permission_guard("listing", "update")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ListingResponse]:
    return BaseResponse(data=service.update_listing_status(current_user, listing_id, payload))


@listing_router.delete("/{listing_id}", response_model=BaseResponse[ListingResponse], summary="Soft delete listing")
def delete_listing(
    listing_id: int,
    current_user: User = Depends(permission_guard("listing", "delete")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ListingResponse]:
    return BaseResponse(data=service.delete_listing(current_user, listing_id))


@listing_router.get("/import-jobs", response_model=BaseResponse[list[ImportJobResponse]], summary="List import jobs")
def list_import_jobs(
    current_user: User = Depends(permission_guard("listing", "read")),
    service: ListingService = Depends(get_listing_service),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> BaseResponse[list[ImportJobResponse]]:
    jobs = service.db.list_import_jobs(current_user.tenant_id, limit=limit, offset=offset)
    return BaseResponse(data=[ImportJobResponse.model_validate(job) for job in jobs])


@listing_router.get("/import-jobs/{job_id}", response_model=BaseResponse[ImportJobResponse], summary="Get import job")
def get_import_job(
    job_id: int,
    current_user: User = Depends(permission_guard("listing", "read")),
    service: ListingService = Depends(get_listing_service),
) -> BaseResponse[ImportJobResponse]:
    _ = current_user
    job = service.db.find_import_job(job_id)
    return BaseResponse(data=ImportJobResponse.model_validate(job))
