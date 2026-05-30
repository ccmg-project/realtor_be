"""Listing business logic service."""
from __future__ import annotations

from collections.abc import Callable
import hashlib
import json
from pathlib import Path

from fastapi import Depends
from openpyxl import load_workbook

from app.core.logger import logger

from app.models.listing import Listing
from app.models.user import User
from app.repositories.audit_repository import AuditDatabaseService, build_audit_db
from app.repositories.listing_repository import ListingDatabaseService, build_listing_db
from app.utils.location_mapper import location_mapper
from app.schemas.listing import (
    ImportJobResponse,
    ListingCreate,
    ListingExcelImportRequest,
    ListingImportItem,
    ListingImportRequest,
    ListingImportResponse,
    ListingImportRowResult,
    ListingStatusUpdate,
    ListingUpdate,
)
from app.security.exceptions import ListingForbiddenError, ListingNotFoundError, ListingValidationError


class ListingService:
    """Service layer for Listing domain logic."""

    ALLOWED_STATUSES = {"draft", "active", "inactive", "sold", "rented"}

    def __init__(self, db: ListingDatabaseService, audit_db: AuditDatabaseService | None = None):
        self.db = db
        self.audit_db = audit_db

    def create_listing(self, current_user: User, data: ListingCreate) -> Listing:
        self._ensure_tenant_scope(current_user)
        self._validate_status(data.status)
        logger.info("[ListingService] Creating listing '%s' for tenant %s (broker: %s)", data.title, current_user.tenant_id, current_user.id)

        create_data = data.model_dump()
        create_data["tenant_id"] = current_user.tenant_id
        create_data["created_by"] = current_user.id
        create_data["updated_by"] = current_user.id
        create_data["owner_user_id"] = current_user.id
        listing = self.db.create(create_data)
        self._write_audit(
            current_user=current_user,
            action="listing.created",
            resource_id=listing.id,
            before=None,
            after=listing,
        )
        self.db.commit()
        self.db.refresh(listing)
        logger.info("[ListingService] Successfully created listing id %s", listing.id)

        # Sync to Qdrant vector store
        self._sync_listings_to_qdrant([listing])

        return listing

    def import_listings(self, current_user: User, payload: ListingImportRequest) -> ListingImportResponse:
        self._ensure_tenant_scope(current_user)
        if payload.items:
            items = [item.model_dump() for item in payload.items]
            return self._import_items(current_user, payload.source_type, payload.replace_existing, items)

        items = self._load_json_items(payload.raw_items)
        return self._import_items(
            current_user,
            payload.source_type,
            payload.replace_existing,
            items,
            normalize_fn=self._normalize_raw_item,
        )

    def import_listings_from_excel(self, current_user: User, file_path: str | Path, payload: ListingExcelImportRequest) -> ListingImportResponse:
        self._ensure_tenant_scope(current_user)
        rows = self._read_excel_rows(Path(file_path), payload.sheet_name)
        return self._import_items(
            current_user,
            payload.source_type,
            payload.replace_existing,
            items=rows,
            normalize_fn=self._normalize_excel_row,
        )

    def _import_items(
        self,
        current_user: User,
        source_type: str,
        replace_existing: bool,
        items: list[dict],
        normalize_fn: Callable[[dict], dict] | None = None,
    ) -> ListingImportResponse:
        logger.info("[ListingService] Starting listing import of %d items for tenant %s (broker: %s)", len(items), current_user.tenant_id, current_user.id)
        import_job = self.db.create_import_job(
            {
                "tenant_id": current_user.tenant_id,
                "created_by": current_user.id,
                "source_type": source_type,
                "status": "running",
                "total_rows": len(items),
                "success_rows": 0,
                "failed_rows": 0,
                "result_json": {"replace_existing": replace_existing, "results": []},
            }
        )

        results: list[ListingImportRowResult] = []
        success_rows = 0
        failed_rows = 0
        skipped_rows = 0
        synced_ids = []

        try:
            for index, item in enumerate(items):
                source_ref = item.get("source_ref")
                try:
                    with self.db.session.begin_nested():
                        if normalize_fn:
                            normalized_item = normalize_fn(item)
                        else:
                            normalized_item = item

                        row_result = self._import_row(current_user, source_type, replace_existing, index, normalized_item)
                    results.append(row_result)
                    if row_result.status in {"created", "updated"}:
                        success_rows += 1
                        if row_result.listing_id:
                            synced_ids.append(row_result.listing_id)
                    elif row_result.status == "skipped":
                        skipped_rows += 1
                    elif row_result.status == "failed":
                        failed_rows += 1
                except Exception as exc:  # noqa: BLE001
                    failed_rows += 1
                    results.append(
                        ListingImportRowResult(
                            index=index,
                            source_ref=source_ref,
                            title=item.get("title"),
                            status="failed",
                            listing_id=None,
                            message=str(exc),
                        )
                    )

            status = "success" if failed_rows == 0 else ("partial_success" if success_rows > 0 else "failed")
            self.db.update_import_job(
                import_job,
                {
                    "status": status,
                    "success_rows": success_rows,
                    "failed_rows": failed_rows,
                    "result_json": {
                        "replace_existing": replace_existing,
                        "results": [row.model_dump() for row in results],
                    },
                },
            )
            self.db.commit()
            self.db.refresh(import_job)

            # Sync successfully created or updated listings to Qdrant
            if synced_ids:
                try:
                    listings_to_sync = self.db.find_by_ids(synced_ids, current_user.tenant_id)
                    self._sync_listings_to_qdrant(listings_to_sync)
                except Exception as sync_exc:
                    logger.error("[ListingService] Failed to load listings or sync to Qdrant: %s", sync_exc)

            logger.info("[ListingService] Completed listing import. Success: %d, Failed: %d, Skipped: %d", success_rows, failed_rows, skipped_rows)
            return ListingImportResponse(
                job=ImportJobResponse.model_validate(import_job),
                total_rows=len(items),
                success_rows=success_rows,
                failed_rows=failed_rows,
                skipped_rows=skipped_rows,
                results=results,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("[ListingService] Import job failed with exception: %s", exc)
            self.db.update_import_job(import_job, {"status": "failed", "error_message": str(exc)})
            self.db.commit()
            self.db.refresh(import_job)
            raise

    def _load_json_items(self, raw_items: list[dict]) -> list[dict]:
        if len(raw_items) != 1:
            raise ListingValidationError("import-json expects exactly one JSON file payload in raw_items")

        file_payload = raw_items[0]
        if not isinstance(file_payload, dict) or "file_path" not in file_payload:
            raise ListingValidationError("import-json requires raw_items[0].file_path")

        file_path = Path(str(file_payload["file_path"]))
        if not file_path.exists():
            raise ListingValidationError(f"JSON file not found: {file_path}")

        with file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, list):
            raise ListingValidationError("Expected JSON root to be a list of listings")

        return data

    def _read_excel_rows(self, file_path: Path, sheet_name: str | None) -> list[dict]:
        if not file_path.exists():
            raise ListingValidationError(f"Excel file not found: {file_path}")

        workbook = load_workbook(file_path, read_only=True, data_only=True)
        # cspell:ignore sheetnames
        worksheet = workbook[sheet_name] if sheet_name and sheet_name in workbook.sheetnames else workbook.active
        rows = list(worksheet.iter_rows(values_only=True))
        if not rows:
            return []

        headers = [str(cell).strip().lower() if cell is not None else "" for cell in rows[0]]
        if not any(headers):
            raise ListingValidationError("Excel file is missing headers")

        required_headers = {"tiêu đề", "giao dịch", "loại bđs"}
        if not required_headers.issubset({header for header in headers if header}):
            raise ListingValidationError("Excel file is missing required headers (Tiêu đề, Giao dịch, Loại BĐS)")

        records: list[dict] = []
        for row in rows[1:]:
            # Bỏ qua dòng hướng dẫn (dòng có chứa ký tự '(' ở đầu)
            if any(str(cell).strip().startswith("(") for cell in row if cell):
                continue
                
            record = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}
            records.append(record)
        return records

    def _normalize_excel_row(self, row: dict) -> dict:
        def get_val(key: str, default: str | int | float | None = None) -> str | int | float | None:
            return row.get(key) if row.get(key) is not None else default

        # Map Listing Type
        giao_dich = str(get_val("giao dịch", "")).strip()
        listing_type = "sale"
        if giao_dich == "Cho thuê":
            listing_type = "rent"

        # Map Property Type
        loai_bds = str(get_val("loại bđs", "")).strip()
        property_type = "house"
        if loai_bds == "Căn hộ":
            property_type = "apartment"
        elif loai_bds == "Đất nền":
            property_type = "land"
        elif loai_bds == "Biệt thự":
            property_type = "villa"

        # Map Status
        trang_thai = str(get_val("trạng thái", "")).strip()
        status = "active"
        if trang_thai == "Ngưng giao dịch":
            status = "inactive"

        # Pack location_json
        tinh = str(get_val("tỉnh/thành phố", "")).strip()
        quan = str(get_val("quận/huyện", "")).strip()
        phuong = str(get_val("phường/xã", "")).strip()
        duong = str(get_val("tên đường", "")).strip()
        nha = str(get_val("số nhà", "")).strip()

        location_json = {}
        if tinh:
            mapped_loc = location_mapper.match_location(tinh, quan if quan else None, phuong if phuong else None)
            if not mapped_loc:
                raise ListingValidationError(f"Không tìm thấy địa chỉ hợp lệ cho Tỉnh/Huyện/Xã đã nhập: {tinh} - {quan} - {phuong}")
            location_json.update(mapped_loc)

        if duong: location_json["street"] = duong
        if nha: location_json["detail"] = nha

        address_parts = [p for p in [nha, duong, location_json.get("ward_name"), location_json.get("district_name"), location_json.get("province_name")] if p]
        address_text = ", ".join(map(str, address_parts)) if address_parts else None

        # Chỉ giữ lại *_code, street, detail — không lưu *_name vào DB
        _NAME_KEYS = {"province_name", "district_name", "ward_name"}
        location_json = {k: v for k, v in location_json.items() if k not in _NAME_KEYS}

        # Pack attributes
        attributes = {}
        mat_tien = get_val("mặt tiền (m)")
        duong_vao = get_val("đường vào (m)")
        phong_ngu = get_val("số phòng ngủ")
        phong_tam = get_val("số phòng tắm")
        so_tang = get_val("số tầng")
        huong_nha = get_val("hướng nhà")
        huong_bc = get_val("hướng ban công")
        phap_ly = get_val("pháp lý")
        noi_that = get_val("nội thất")

        try:
            if mat_tien is not None and str(mat_tien).strip(): attributes["front"] = float(mat_tien)
            if duong_vao is not None and str(duong_vao).strip(): attributes["road_width"] = float(duong_vao)
            if phong_ngu is not None and str(phong_ngu).strip(): attributes["room"] = int(float(phong_ngu))
            if phong_tam is not None and str(phong_tam).strip(): attributes["toilet"] = int(float(phong_tam))
            if so_tang is not None and str(so_tang).strip(): attributes["floor"] = int(float(so_tang))
        except ValueError:
            pass

        if huong_nha: attributes["direction"] = str(huong_nha).strip()
        if huong_bc: attributes["balcony_direction"] = str(huong_bc).strip()
        if phap_ly: attributes["legal_status"] = str(phap_ly).strip()
        if noi_that: attributes["furniture"] = str(noi_that).strip()

        # Parse extra_features (Thông số khác)
        extra_text = str(get_val("thông số khác", "")).strip()
        if extra_text:
            parts = [p.strip() for p in extra_text.split(",") if p.strip()]
            if parts:
                attributes["extra_features"] = parts

        # Pack tags
        tien_ich = get_val("tiện ích (tags)")
        tags = [t.strip() for t in str(tien_ich).split(",") if t.strip()] if tien_ich else []

        # Pack media
        hinh_anh = get_val("hình ảnh")
        media = []
        if hinh_anh:
            for link in str(hinh_anh).split(","):
                if link.strip():
                    media.append({"url": link.strip(), "image": link.strip()})

        # Format Price
        price_val = get_val("giá (vnđ)")
        price = 0.0
        if price_val is not None:
            try:
                if isinstance(price_val, str):
                    price = float(price_val.replace(",", "").replace(".", ""))
                else:
                    price = float(price_val)
            except ValueError:
                pass

        area_val = get_val("diện tích (m2)")
        area = 0.0
        if area_val is not None:
            try:
                area = float(area_val)
            except ValueError:
                pass

        # Validate title - bắt buộc phải có
        title_raw = str(get_val("tiêu đề") or "").strip()
        if not title_raw:
            raise ListingValidationError("Tiêu đề là bắt buộc, không được để trống")

        # Sinh source_ref bằng cách hash nội dung để tránh trùng giữa các file khác nhau
        stt = str(get_val("số thứ tự (stt)") or "")
        hash_input = f"{title_raw}|{address_text or ''}|{price}|{area}|{stt}"
        content_hash = hashlib.sha1(hash_input.encode("utf-8")).hexdigest()[:16]
        source_ref = f"excel-{content_hash}"

        return ListingImportItem(
            source_ref=source_ref,
            title=title_raw,
            description=str(get_val("mô tả")) if get_val("mô tả") else None,
            price=price,
            area=area,
            listing_type=listing_type,
            property_type=property_type,
            status=status,
            address_text=address_text,
            location_json=location_json,
            geo={},
            tags=tags,
            attributes=attributes,
            media=media,
            owner_user_id=None,
            created_by=None,
            updated_by=None,
        ).model_dump()

    def _normalize_raw_item(self, item: dict) -> dict:
        location = item.get("location") or {}
        price_dict = item.get("price") or {}
        additional = item.get("additional") or {}
        images = item.get("images") or []

        address_parts: list[str] = []
        for key, label in (("number", None), ("street", None), ("ward", "Ward"), ("district", "District"), ("province", "Province")):
            value = location.get(key)
            if not value or value == "NaN":
                continue
            address_parts.append(f"{label} {value}".strip() if label else str(value))

        absolute_price = price_dict.get("absolute")
        if absolute_price is None and isinstance(item.get("price_absolute"), (int, float)):
            absolute_price = item.get("price_absolute")
        price = float(absolute_price or 0) * 1_000_000 if absolute_price is not None else 0.0

        segment = item.get("segment")
        property_type = "land" if segment == 4 else item.get("property_type") or "house"
        listing_type = item.get("listing_type") or ("rent" if price_dict.get("unit") == "month" else "sale")
        status = item.get("status") or "active"
        tags = item.get("attribute") or item.get("tags") or additional.get("attribute") or []

        if isinstance(tags, str):
            tags = [tags]
        if not isinstance(tags, list):
            tags = []

        normalized = ListingImportItem(
            source_ref=item.get("source_ref") or item.get("id"),
            title=item.get("title") or item.get("name") or "Untitled",
            description=item.get("description") or "",
            price=price,
            area=item.get("area") or 0,
            listing_type=listing_type,
            property_type=property_type,
            status=status,
            address_text=", ".join(address_parts) if address_parts else None,
            location_json=location,
            geo=item.get("geo") or item.get("coordinates") or {},
            tags=tags,
            attributes=additional,
            media=images if isinstance(images, list) else [],
            owner_user_id=item.get("owner_user_id"),
            created_by=item.get("created_by"),
            updated_by=item.get("updated_by"),
        )
        return normalized.model_dump()

    def _import_row(self, current_user: User, source_type: str, replace_existing: bool, index: int, row: dict) -> ListingImportRowResult:
        self._validate_status(row.get("status", "draft"), allow_none=True)

        source_ref = row.get("source_ref")
        existing = self.db.find_by_source_ref(current_user.tenant_id, source_type, source_ref)
        payload = {
            "tenant_id": current_user.tenant_id,
            "source_type": source_type,
            "source_ref": None if source_ref is None else str(source_ref),
            "title": row.get("title"),
            "description": row.get("description"),
            "price": row.get("price", 0),
            "area": row.get("area", 0),
            "listing_type": row.get("listing_type"),
            "property_type": row.get("property_type"),
            "status": row.get("status", "draft"),
            "address_text": row.get("address_text"),
            "location_json": row.get("location_json") or {},
            "geo": row.get("geo") or {},
            "tags": row.get("tags") or [],
            "attributes": row.get("attributes") or {},
            "media": row.get("media") or [],
            "owner_user_id": row.get("owner_user_id") or current_user.id,
            "created_by": row.get("created_by") or current_user.id,
            "updated_by": row.get("updated_by") or current_user.id,
        }

        title = row.get("title")
        if existing:
            if not replace_existing:
                return ListingImportRowResult(index=index, source_ref=source_ref, title=title, status="skipped", listing_id=existing.id, message="Listing already exists")
            updated = self.db.update(existing, payload)
            self.db.refresh(updated)
            return ListingImportRowResult(index=index, source_ref=source_ref, title=title, status="updated", listing_id=updated.id, message="Listing updated from import")

        created = self.db.create(payload)
        self.db.refresh(created)
        return ListingImportRowResult(index=index, source_ref=source_ref, title=title, status="created", listing_id=created.id, message="Listing created from import")

    def get_listing(self, current_user: User, listing_id: int) -> Listing:
        listing = self.db.find_active_by_id(listing_id, current_user.tenant_id)
        if not listing:
            raise ListingNotFoundError(listing_id)
        return listing

    def list_listings(
        self,
        current_user: User,
        status: str | None = None,
        keyword: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        min_area: float | None = None,
        max_area: float | None = None,
        property_type: str | None = None,
        listing_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Listing], int]:
        self._ensure_tenant_scope(current_user)
        self._validate_status(status, allow_none=True)
        return self.db.list_by_tenant(
            tenant_id=current_user.tenant_id,
            status=status,
            keyword=keyword,
            min_price=min_price,
            max_price=max_price,
            min_area=min_area,
            max_area=max_area,
            property_type=property_type,
            listing_type=listing_type,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    def update_listing(self, current_user: User, listing_id: int, data: ListingUpdate) -> Listing:
        logger.info("[ListingService] Updating listing id %s", listing_id)
        listing = self.get_listing(current_user, listing_id)
        self._enforce_ownership(current_user, listing)

        update_data = data.model_dump(exclude_unset=True)
        if "status" in update_data:
            self._validate_status(update_data["status"])

        if not update_data:
            logger.info("[ListingService] No update fields specified for listing id %s", listing_id)
            return listing

        before = self._snapshot_listing(listing)
        update_data["updated_by"] = current_user.id
        updated_listing = self.db.update(listing, update_data)
        self._write_audit(
            current_user=current_user,
            action="listing.updated",
            resource_id=updated_listing.id,
            before=before,
            after=updated_listing,
        )
        self.db.commit()
        self.db.refresh(updated_listing)
        logger.info("[ListingService] Successfully updated listing id %s", listing_id)
        return updated_listing

    def update_listing_status(self, current_user: User, listing_id: int, data: ListingStatusUpdate) -> Listing:
        logger.info("[ListingService] Updating status of listing id %s to '%s'", listing_id, data.status)
        listing = self.get_listing(current_user, listing_id)
        self._enforce_ownership(current_user, listing)
        self._validate_status(data.status)

        before = self._snapshot_listing(listing)
        updated_listing = self.db.update(listing, {"status": data.status, "updated_by": current_user.id})
        self._write_audit(
            current_user=current_user,
            action="listing.status_changed",
            resource_id=updated_listing.id,
            before=before,
            after=updated_listing,
        )
        self.db.commit()
        self.db.refresh(updated_listing)
        logger.info("[ListingService] Successfully updated status of listing id %s to '%s'", listing_id, data.status)
        return updated_listing

    def delete_listing(self, current_user: User, listing_id: int) -> Listing:
        logger.info("[ListingService] Soft deleting listing id %s", listing_id)
        listing = self.get_listing(current_user, listing_id)
        self._enforce_ownership(current_user, listing)
        before = self._snapshot_listing(listing)
        deleted_listing = self.db.soft_delete(listing)
        self._write_audit(
            current_user=current_user,
            action="listing.deleted",
            resource_id=deleted_listing.id,
            before=before,
            after=deleted_listing,
        )
        self.db.commit()
        self.db.refresh(deleted_listing)
        logger.info("[ListingService] Successfully deleted listing id %s", listing_id)
        return deleted_listing

    def _write_audit(self, current_user: User, action: str, resource_id: int | None, before: Listing | dict | None, after: Listing | dict | None) -> None:
        if self.audit_db is None:
            return

        try:
            self.audit_db.log_action(
                action=action,
                resource_type="listing",
                resource_id=resource_id,
                tenant_id=current_user.tenant_id,
                actor_user_id=current_user.id,
                before=self._snapshot_payload(before),
                after=self._snapshot_payload(after),
            )
        except Exception:  # noqa: BLE001
            # Audit must not break the primary listing flow in MVP.
            pass

    def _snapshot_payload(self, value: Listing | dict | None) -> dict:
        if value is None:
            return {}
        if isinstance(value, dict):
            return value
        return self._snapshot_listing(value)

    def _snapshot_listing(self, listing: Listing) -> dict:
        return {
            "id": listing.id,
            "tenant_id": listing.tenant_id,
            "title": listing.title,
            "price": float(listing.price or 0),
            "area": float(listing.area or 0),
            "listing_type": listing.listing_type,
            "property_type": listing.property_type,
            "status": listing.status,
            "address_text": listing.address_text,
            "owner_user_id": listing.owner_user_id,
            "created_by": listing.created_by,
            "updated_by": listing.updated_by,
            "deleted_at": listing.deleted_at.isoformat() if listing.deleted_at else None,
            "updated_at": listing.updated_at.isoformat() if listing.updated_at else None,
        }

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise ListingForbiddenError("Tenant scope required")

    def _validate_status(self, status: str | None, allow_none: bool = False) -> None:
        if status is None and allow_none:
            return
        if status not in self.ALLOWED_STATUSES:
            raise ListingValidationError(f"Invalid listing status: {status}")

    def _enforce_ownership(self, user: User, listing: Listing) -> None:
        if user.role and user.role.code in ("TENANT_ADMIN", "SUPER_ADMIN"):
            return
        if listing.created_by != user.id:
            raise ListingForbiddenError()

    def _sync_listings_to_qdrant(self, listings: list[Listing]) -> None:
        if not listings:
            return

        try:
            from qdrant_client import QdrantClient
            from qdrant_client.http.models import Distance, VectorParams, PointStruct
            from app.core.config import get_settings
            from app.orchestrator.embedding import EmbeddingService

            settings = get_settings()
            if not settings.qdrant_url:
                logger.warning("[ListingService] Qdrant URL is not configured. Skipping vector sync.")
                return

            qdrant_url = settings.qdrant_url
            qdrant_api_key = settings.qdrant_api_key or None
            collection_name = "listings_semantic"

            q_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
            embed_service = EmbeddingService.get_instance()
            vector_size = embed_service.dimension

            # Verify collection existence or create it
            try:
                collections = [c.name for c in q_client.get_collections().collections]
                if collection_name not in collections:
                    q_client.create_collection(
                        collection_name=collection_name,
                        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
                    )
                    logger.info("[ListingService] Created Qdrant collection '%s' with size %d", collection_name, vector_size)
            except Exception as conn_err:
                logger.error("[ListingService] Failed to check or create Qdrant collection: %s", conn_err)
                return

            points = []
            for listing in listings:
                text_parts = []
                if listing.title:
                    text_parts.append(listing.title)
                if listing.description:
                    text_parts.append(listing.description)
                if listing.address_text:
                    text_parts.append(f"Address: {listing.address_text}")
                if listing.tags:
                    tags_str = ", ".join(str(t) for t in listing.tags if t)
                    if tags_str:
                        text_parts.append(f"Tags: {tags_str}")
                
                text_to_embed = "\n".join(text_parts)
                if not text_to_embed.strip():
                    text_to_embed = "Untitled listing"

                try:
                    vector = embed_service.encode_single(text_to_embed)
                    points.append(
                        PointStruct(
                            id=listing.id,
                            vector=vector,
                            payload={
                                "listing_id": listing.id,
                                "tenant_id": listing.tenant_id,
                                "title": listing.title
                            }
                        )
                    )
                except Exception as emb_err:
                    logger.error("[ListingService] Failed to generate embedding for listing %s: %s", listing.id, emb_err)

            if points:
                batch_size = 50
                for i in range(0, len(points), batch_size):
                    batch = points[i : i + batch_size]
                    q_client.upsert(collection_name=collection_name, points=batch)
                logger.info("[ListingService] Successfully synced %d listings to Qdrant collection '%s'", len(points), collection_name)
            else:
                logger.info("[ListingService] No valid points to sync to Qdrant.")

        except Exception as e:
            logger.error("[ListingService] Error syncing listings to Qdrant: %s", e, exc_info=True)


def get_listing_service(
    db: ListingDatabaseService = Depends(build_listing_db),
    audit_db: AuditDatabaseService = Depends(build_audit_db),
) -> ListingService:
    return ListingService(db, audit_db)
