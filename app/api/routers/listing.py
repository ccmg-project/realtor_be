"""Listing API routes."""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Query, UploadFile, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette.datastructures import UploadFile as StarletteUploadFile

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
from app.services.cloudinary import CloudinaryService, get_cloudinary_service
from app.security.exceptions import ListingValidationError
from app.services.listing import ListingService, get_listing_service

listing_router = APIRouter(prefix="/listings", tags=["listings"], dependencies=[Depends(get_tenant_context)])


async def get_create_listing_payload_and_files(
    request: Request,
) -> tuple[ListingCreate, list[StarletteUploadFile]]:
    """FastAPI dependency to parse ListingCreate from either JSON or multipart/form-data.

    Supports two multipart modes:
    - Individual fields mode (new, Swagger-friendly): each ListingCreate field is a
      separate form key. Complex fields (location_json, geo, tags, attributes) are
      passed as JSON strings.
    - Legacy payload mode: a single 'payload' form key containing the full JSON string.
    """
    import json as _json

    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type:
        form_data = await request.form()

        # ── Collect uploaded files ────────────────────────────────────────────
        files: list[StarletteUploadFile] = [
            value
            for _, value in form_data.multi_items()
            if isinstance(value, StarletteUploadFile)
        ]

        # ── Legacy path: single 'payload' JSON string ─────────────────────────
        payload_str = form_data.get("payload")
        if payload_str:
            try:
                data = ListingCreate.model_validate_json(payload_str)
                return data, files
            except ValidationError as e:
                raise RequestValidationError(e.errors())
            except Exception as e:
                raise ListingValidationError(f"Invalid JSON in 'payload': {str(e)}")

        # ── Individual fields path (Swagger UI friendly) ──────────────────────
        def _parse_json_field(key: str, default):
            """Parse a JSON-string form field, returning default if absent/empty."""
            raw = form_data.get(key)
            if not raw:
                return default
            try:
                return _json.loads(raw)
            except _json.JSONDecodeError as exc:
                raise ListingValidationError(
                    f"Field '{key}' must be valid JSON: {exc}"
                )

        def _get_str(key: str, default=None):
            val = form_data.get(key)
            return val if val is not None else default

        def _get_float(key: str, default=0.0):
            val = form_data.get(key)
            if val is None:
                return default
            try:
                return float(val)
            except ValueError:
                raise ListingValidationError(f"Field '{key}' must be a number")

        raw_dict = {
            "title": _get_str("title"),
            "listing_type": _get_str("listing_type"),
            "property_type": _get_str("property_type"),
            "description": _get_str("description"),
            "price": _get_float("price", 0.0),
            "area": _get_float("area", 0.0),
            "status": _get_str("status", "draft"),
            "address_text": _get_str("address_text"),
            "location_json": _parse_json_field("location_json", {}),
            "geo": _parse_json_field("geo", {}),
            "tags": _parse_json_field("tags", []),
            "attributes": _parse_json_field("attributes", {}),
            "media": [],
        }

        try:
            data = ListingCreate.model_validate(raw_dict)
            return data, files
        except ValidationError as e:
            raise RequestValidationError(e.errors())

    else:
        # ── application/json path ─────────────────────────────────────────────
        try:
            body = await request.json()
            data = ListingCreate.model_validate(body)
            return data, []
        except ValidationError as e:
            raise RequestValidationError(e.errors())
        except Exception as e:
            raise ListingValidationError(f"Invalid JSON payload: {str(e)}")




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
    payload_and_files: tuple[ListingCreate, list[StarletteUploadFile]] = Depends(get_create_listing_payload_and_files),
    current_user: User = Depends(permission_guard("listing", "create")),
    service: ListingService = Depends(get_listing_service),
    cloudinary_service: CloudinaryService = Depends(get_cloudinary_service),
) -> BaseResponse[ListingResponse]:
    payload, files = payload_and_files
    
    # Upload images to Cloudinary first
    if files:
        uploaded_urls = cloudinary_service.upload_images(files, folder="listings")
        for url in uploaded_urls:
            payload.media.append({"url": url, "image": url})
            
    return BaseResponse(data=service.create_listing(current_user, payload))


@listing_router.put("/{listing_id}/uploadimage", response_model=BaseResponse[ListingResponse], summary="Upload images for listing")
def upload_listing_images(
    listing_id: int,
    files: list[UploadFile] = File(...),
    current_user: User = Depends(permission_guard("listing", "update")),
    service: ListingService = Depends(get_listing_service),
    cloudinary_service: CloudinaryService = Depends(get_cloudinary_service),
) -> BaseResponse[ListingResponse]:
    # Ensure listing exists and user has permission
    listing = service.get_listing(current_user, listing_id)
    
    if not files:
        raise ListingValidationError("Missing files")
        
    # Upload images to Cloudinary
    uploaded_urls = cloudinary_service.upload_images(files, folder="listings")
    
    # Append to existing media list
    current_media = list(listing.media) if listing.media else []
    for url in uploaded_urls:
        current_media.append({"url": url, "image": url})
        
    # Update listing via service
    updated_listing = service.update_listing(current_user, listing_id, ListingUpdate(media=current_media))
    return BaseResponse(data=updated_listing)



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
