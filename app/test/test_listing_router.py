from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.schemas.listing import ListingCreate, ListingStatusUpdate, ListingUpdate
from app.security.exceptions import AuthenticationError, ListingForbiddenError, ListingNotFoundError, ListingValidationError, PermissionDeniedError


class FakeListing:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "tenant_id": 1,
            "created_by": 1,
            "updated_by": 1,
            "owner_user_id": 1,
            "title": "Listing A",
            "description": "Test listing",
            "price": 3000000000,
            "area": 72,
            "listing_type": "sale",
            "property_type": "apartment",
            "status": "active",
            "address_text": "Thu Duc, HCMC",
            "location_json": {},
            "geo": {},
            "tags": [],
            "attributes": {},
            "media": [],
            "source_type": "manual",
            "source_ref": None,
            "view_count": 0,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeImportJob:
    def __init__(self, **kwargs):
        now = datetime.now(timezone.utc)
        defaults = {
            "id": 1,
            "tenant_id": 1,
            "created_by": 1,
            "source_type": "crawl",
            "file_url": None,
            "status": "success",
            "total_rows": 1,
            "success_rows": 1,
            "failed_rows": 0,
            "result_json": {},
            "error_message": None,
            "created_at": now,
            "updated_at": now,
        }
        defaults.update(kwargs)
        self.__dict__.update(defaults)


class FakeListingService:
    def __init__(self):
        self.calls: list[tuple[str, tuple, dict]] = []
        self.list_result = ([FakeListing(id=11), FakeListing(id=12, title="Listing B")], 2)
        self.created = FakeListing(id=99)
        self.import_response = {
            "job": FakeImportJob(),
            "total_rows": 1,
            "success_rows": 1,
            "failed_rows": 0,
            "skipped_rows": 0,
            "results": [],
        }
        self.db = SimpleNamespace(
            list_import_jobs=MagicMock(return_value=[]),
            find_import_job=MagicMock(return_value=FakeImportJob(id=7)),
        )

    def list_listings(self, current_user: User, **filters):
        self.calls.append(("list", (current_user,), filters))
        return self.list_result

    def create_listing(self, current_user: User, payload: ListingCreate):
        self.calls.append(("create", (current_user, payload), {}))
        return self.created

    def import_listings(self, current_user: User, payload):
        self.calls.append(("import-json", (current_user, payload), {}))
        return self.import_response

    def import_listings_from_excel(self, current_user: User, file_path, payload):
        self.calls.append(("import-excel", (current_user, Path(file_path), payload), {}))
        return self.import_response

    def get_listing(self, current_user: User, listing_id: int):
        self.calls.append(("get", (current_user, listing_id), {}))
        return FakeListing(id=listing_id)

    def update_listing(self, current_user: User, listing_id: int, payload: ListingUpdate):
        self.calls.append(("update", (current_user, listing_id, payload), {}))
        return FakeListing(id=listing_id, title=payload.title or "Listing A")

    def update_listing_status(self, current_user: User, listing_id: int, payload: ListingStatusUpdate):
        self.calls.append(("status", (current_user, listing_id, payload), {}))
        return FakeListing(id=listing_id, status=payload.status)

    def delete_listing(self, current_user: User, listing_id: int):
        self.calls.append(("delete", (current_user, listing_id), {}))
        return FakeListing(id=listing_id, status="inactive", deleted_at=datetime.now(timezone.utc))


class RealImportService(FakeListingService):
    def __init__(self):
        super().__init__()
        from app.services.listing import ListingService

        self.real = ListingService(self.db)

    def import_listings(self, current_user: User, payload):
        return self.real.import_listings(current_user, payload)

    def import_listings_from_excel(self, current_user: User, file_path, payload):
        return self.real.import_listings_from_excel(current_user, file_path, payload)


class ExceptionRaisingService(FakeListingService):
    def __init__(self, exc: Exception):
        super().__init__()
        self.exc = exc

    def list_listings(self, current_user: User, **filters):
        raise self.exc

    def create_listing(self, current_user: User, payload: ListingCreate):
        raise self.exc

    def import_listings(self, current_user: User, payload):
        raise self.exc

    def import_listings_from_excel(self, current_user: User, file_path, payload):
        raise self.exc

    def get_listing(self, current_user: User, listing_id: int):
        raise self.exc

    def update_listing(self, current_user: User, listing_id: int, payload: ListingUpdate):
        raise self.exc

    def update_listing_status(self, current_user: User, listing_id: int, payload: ListingStatusUpdate):
        raise self.exc

    def delete_listing(self, current_user: User, listing_id: int):
        raise self.exc


def make_user(*, tenant_id: int | None = 1, role_code: str = "TENANT_ADMIN", user_id: int = 1) -> SimpleNamespace:
    return SimpleNamespace(
        id=user_id,
        tenant_id=tenant_id,
        email="broker@realtor.ai",
        phone=None,
        full_name="Broker",
        password_hash="x",
        status="active",
        role_id=1,
        broker_settings={},
        role=SimpleNamespace(code=role_code),
    )


def client_with_overrides(*, user: SimpleNamespace | None = None, service: FakeListingService | None = None) -> TestClient:
    test_app: FastAPI = app
    test_app.dependency_overrides.clear()
    from app.api.dependencies.tenant import get_tenant_context
    from app.api.dependencies.auth import get_current_user
    from app.repositories.permission_repository import build_permission_db
    from app.services.listing import get_listing_service

    if user is None:
        user = make_user()
    if service is None:
        service = FakeListingService()

    async def override_tenant_context():
        if user.tenant_id is None and user.role.code != "SUPER_ADMIN":
            raise PermissionDeniedError("Missing tenant context")
        return SimpleNamespace(tenant_id=user.tenant_id)

    async def override_get_current_user():
        if user is None:
            raise AuthenticationError("User not found in test override")
        return user

    def override_build_permission_db():
        mock_db = MagicMock()
        mock_db.list_for_role.return_value = []
        return mock_db

    test_app.dependency_overrides[get_tenant_context] = override_tenant_context
    test_app.dependency_overrides[get_current_user] = override_get_current_user
    test_app.dependency_overrides[build_permission_db] = override_build_permission_db
    test_app.dependency_overrides[get_listing_service] = lambda: service

    return TestClient(test_app)


def teardown_function():
    app.dependency_overrides.clear()


def test_list_listings_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.get("/api/v1/listings?limit=10&offset=0&status=active&keyword=Thu+Duc")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["status_code"] == 200
    data = body["data"]
    assert data["total"] == 2
    assert data["limit"] == 10
    assert data["offset"] == 0
    assert len(data["items"]) == 2
    assert service.calls[0][0] == "list"
    assert service.calls[0][2]["status"] == "active"
    assert service.calls[0][2]["keyword"] == "Thu Duc"


def test_create_listing_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    payload = {
        "title": "Listing A",
        "description": "Nice apartment",
        "price": 3500000000,
        "area": 72,
        "listing_type": "sale",
        "property_type": "apartment",
        "status": "draft",
        "address_text": "Thu Duc",
        "location_json": {},
        "geo": {},
        "tags": ["near_school"],
        "attributes": {"bedrooms": 2},
        "media": [],
    }
    response = client.post("/api/v1/listings", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["id"] == 99
    assert data["title"] == "Listing A"
    assert service.calls[0][0] == "create"


def test_import_json_success(tmp_path):
    data_file = tmp_path / "normalized-data.json"
    data_file.write_text(
        "[{'source_ref':'abc','title':'JSON Listing','description':'from json','price':1000,'area':50,'listing_type':'sale','property_type':'house','status':'active','address_text':'HCMC','location_json':{},'geo':{},'tags':[],'attributes':{},'media':[]}]".replace("'", '"'),
        encoding="utf-8",
    )
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.post(
        "/api/v1/listings/import-json",
        json={"raw_items": [{"file_path": str(data_file)}], "source_type": "crawl", "replace_existing": False},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["job"]["source_type"] == "crawl"
    assert service.calls[0][0] == "import-json"


def test_import_json_file_not_found_bubbles_validation_error():
    client = client_with_overrides(service=RealImportService())

    response = client.post(
        "/api/v1/listings/import-json",
        json={"raw_items": [{"file_path": "d:/does-not-exist/normalized-data.json"}], "source_type": "crawl", "replace_existing": False},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert "JSON file not found" in body["message"]


def test_import_json_invalid_format_bubbles_validation_error(tmp_path):
    data_file = tmp_path / "normalized-data.json"
    data_file.write_text('{"not": "a list"}', encoding="utf-8")
    client = client_with_overrides(service=RealImportService())

    response = client.post(
        "/api/v1/listings/import-json",
        json={"raw_items": [{"file_path": str(data_file)}], "source_type": "crawl", "replace_existing": False},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert "Expected JSON root to be a list of listings" in body["message"]


def test_import_excel_success(tmp_path):
    from openpyxl import Workbook

    file_path = tmp_path / "crawl-data.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    ws.append(["source_ref", "title", "description", "price", "area", "listing_type", "property_type", "status", "address_text", "location_json", "geo", "tags", "attributes", "media", "owner_user_id", "created_by", "updated_by"])
    ws.append(["ref-1", "Excel Listing", "desc", 1000, 50, "sale", "house", "active", "HCMC", "{}", "{}", "[]", "{}", "[]", 1, 1, 1])
    wb.save(file_path)

    service = FakeListingService()
    client = client_with_overrides(service=service)

    with file_path.open("rb") as f:
        response = client.post(
            "/api/v1/listings/import-excel?source_type=crawl&replace_existing=false",
            files={"file": ("crawl-data.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["job"]["source_type"] == "crawl"
    assert service.calls[0][0] == "import-excel"


def test_import_excel_missing_header_bubbles_validation_error(tmp_path):
    from openpyxl import Workbook

    file_path = tmp_path / "crawl-data.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    ws.append([])
    ws.append(["ref-1", "Excel Listing"])
    wb.save(file_path)

    client = client_with_overrides(service=RealImportService())

    with file_path.open("rb") as f:
        response = client.post(
            "/api/v1/listings/import-excel?source_type=crawl&replace_existing=false",
            files={"file": ("crawl-data.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False


def test_get_listing_success():
    client = client_with_overrides()

    response = client.get("/api/v1/listings/123")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123


def test_update_listing_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.patch("/api/v1/listings/123", json={"title": "Updated title", "status": "active"})

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123
    assert body["data"]["title"] == "Updated title"
    assert service.calls[0][0] == "update"


def test_update_listing_status_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.patch("/api/v1/listings/123/status", json={"status": "inactive"})

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "inactive"
    assert service.calls[0][0] == "status"


def test_delete_listing_success():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.delete("/api/v1/listings/123")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["id"] == 123
    assert body["data"]["status"] == "inactive"
    assert service.calls[0][0] == "delete"


def test_create_listing_rejects_invalid_status_from_schema():
    client = client_with_overrides()
    payload = {
        "title": "Listing A",
        "description": "Nice apartment",
        "price": 3500000000,
        "area": 72,
        "listing_type": "sale",
        "property_type": "apartment",
        "status": "paused",
        "address_text": "Thu Duc",
        "location_json": {},
        "geo": {},
        "tags": [],
        "attributes": {},
        "media": [],
    }

    response = client.post("/api/v1/listings", json=payload)

    assert response.status_code == 422


def test_update_listing_status_rejects_invalid_status_from_schema():
    client = client_with_overrides()

    response = client.patch("/api/v1/listings/123/status", json={"status": "paused"})

    assert response.status_code == 422


def test_list_listing_rejects_negative_price_filter():
    client = client_with_overrides()

    response = client.get("/api/v1/listings?min_price=-1")

    assert response.status_code == 422


def test_permission_denied_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(PermissionDeniedError("Not enough permissions")))

    response = client.get("/api/v1/listings")

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Not enough permissions"


def test_listing_not_found_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(ListingNotFoundError()))

    response = client.get("/api/v1/listings/999")

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Listing not found"


def test_listing_validation_error_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(ListingValidationError("Invalid listing status: paused")))

    response = client.patch("/api/v1/listings/123/status", json={"status": "inactive"})

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert "Invalid listing status" in body["message"]


def test_listing_forbidden_error_is_bubbled_from_service():
    client = client_with_overrides(service=ExceptionRaisingService(ListingForbiddenError()))

    response = client.delete("/api/v1/listings/123")

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "You do not have permission to modify this listing"


def test_tenant_scope_missing_is_rejected():
    client = client_with_overrides(user=make_user(tenant_id=None))

    response = client.post(
        "/api/v1/listings",
        json={
            "title": "Listing A",
            "description": "Nice apartment",
            "price": 3500000000,
            "area": 72,
            "listing_type": "sale",
            "property_type": "apartment",
            "status": "draft",
            "address_text": "Thu Duc",
            "location_json": {},
            "geo": {},
            "tags": [],
            "attributes": {},
            "media": [],
        },
    )

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "Missing tenant context"


def test_role_without_permission_is_rejected_by_guard():
    user = make_user(role_code="BROKER")
    client = client_with_overrides(user=user)

    response = client.delete("/api/v1/listings/123")

    assert response.status_code == 403
    body = response.json()
    assert body["success"] is False
    assert "Missing permission" in body["message"]


def test_import_excel_partial_success_real(tmp_path):
    from openpyxl import Workbook
    from unittest.mock import MagicMock

    # Create file
    file_path = tmp_path / "crawl-data.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    ws.append(["số thứ tự (stt)", "source_ref", "tiêu đề", "mô tả", "giá (vnđ)", "diện tích (m2)", "giao dịch", "loại bđs", "trạng thái", "tên đường", "thông số khác", "tiện ích (tags)", "hình ảnh"])
    # 1. Valid row
    ws.append(["ref-1", "ref-1", "Excel Listing 1", "desc", 1000, 50, "Bán", "Căn hộ", "Đang giao dịch", "HCMC", "", "", ""])
    # 2. Invalid row: area is negative (fails ge=0)
    ws.append(["ref-2", "ref-2", "Excel Listing 2", "desc", 1000, -50, "Bán", "Căn hộ", "Đang giao dịch", "HCMC", "", "", ""])
    # 3. Invalid row: price is negative (fails ge=0)
    ws.append(["ref-3", "ref-3", "Excel Listing 3", "desc", -2000, 50, "Bán", "Căn hộ", "Đang giao dịch", "HCMC", "", "", ""])
    # 4. Invalid row: negative price (validation error)
    ws.append(["ref-4", "ref-4", "Excel Listing 4", "desc", -100, 50, "Bán", "Căn hộ", "Đang giao dịch", "HCMC", "", "", ""])
    wb.save(file_path)

    # Set up mock DB
    mock_db = MagicMock()
    
    # Mock create_import_job
    fake_job = FakeImportJob(id=123)
    mock_db.create_import_job.return_value = fake_job
    
    # Mock find_by_source_ref to return None (new listing)
    mock_db.find_by_source_ref.return_value = None
    
    # Mock create to return a fake listing
    mock_listing = FakeListing(id=999)
    mock_db.create.return_value = mock_listing
    
    # Mock find_by_ids
    mock_db.find_by_ids.return_value = [mock_listing]

    # Create service
    service = RealImportService()
    service.db = mock_db
    service.real.db = mock_db

    client = client_with_overrides(service=service)

    with file_path.open("rb") as f:
        response = client.post(
            "/api/v1/listings/import-excel?source_type=crawl&replace_existing=false",
            files={"file": ("crawl-data.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["total_rows"] == 4
    assert data["success_rows"] == 1
    assert data["failed_rows"] == 3
    
    results = data["results"]
    assert len(results) == 4
    
    # Row 0: success
    assert results[0]["index"] == 0
    assert results[0]["source_ref"].startswith("excel-")
    assert results[0]["status"] == "created"
    assert results[0]["listing_id"] == 999
    
    # Row 1: failed (price type casting)
    assert results[1]["index"] == 1
    assert results[1]["source_ref"] == "ref-2"
    assert results[1]["status"] == "failed"
    assert any(sub in results[1]["message"].lower() for sub in ["could not convert string to float", "value_error", "validation error"])
    
    # Row 2: failed (invalid status)
    assert results[2]["index"] == 2
    assert results[2]["source_ref"] == "ref-3"
    assert results[2]["status"] == "failed"
    assert any(sub in results[2]["message"].lower() for sub in ["paused", "validation error", "input should be", "value_error"])

    # Row 3: failed (negative price)
    assert results[3]["index"] == 3
    assert results[3]["source_ref"] == "ref-4"
    assert results[3]["status"] == "failed"
    assert any(sub in results[3]["message"].lower() for sub in ["greater than or equal to 0", "validation error", "input should be", "value_error"])


def test_create_listing_multipart_success():
    from app.services.cloudinary import get_cloudinary_service
    
    # Mock Cloudinary
    mock_cloudinary = MagicMock()
    mock_cloudinary.upload_images.return_value = ["https://res.cloudinary.com/realtor/image/upload/v12345/listings/img1.jpg"]
    
    service = FakeListingService()
    
    test_app = app
    test_app.dependency_overrides.clear()
    
    # Set up overrides
    from app.api.dependencies.tenant import get_tenant_context
    from app.api.dependencies.auth import get_current_user
    from app.repositories.permission_repository import build_permission_db
    from app.services.listing import get_listing_service

    user = make_user()
    
    async def override_tenant_context():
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
    test_app.dependency_overrides[get_listing_service] = lambda: service
    test_app.dependency_overrides[get_cloudinary_service] = lambda: mock_cloudinary

    client = TestClient(test_app)

    payload = {
        "title": "Listing A",
        "description": "Nice apartment",
        "price": 3500000000,
        "area": 72,
        "listing_type": "sale",
        "property_type": "apartment",
        "status": "draft",
        "address_text": "Thu Duc",
        "location_json": {},
        "geo": {},
        "tags": ["near_school"],
        "attributes": {"bedrooms": 2},
        "media": [],
    }
    
    import json
    response = client.post(
        "/api/v1/listings",
        data={"payload": json.dumps(payload)},
        files=[("files", ("test_image.jpg", b"fake_image_content", "image/jpeg"))]
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["id"] == 99
    
    # Verify Cloudinary was called
    mock_cloudinary.upload_images.assert_called_once()
    
    # Verify the payload passed to service.create_listing has the uploaded image URL
    created_payload = service.calls[0][1][1]
    assert len(created_payload.media) == 1
    assert created_payload.media[0]["url"] == "https://res.cloudinary.com/realtor/image/upload/v12345/listings/img1.jpg"


def test_upload_listing_images_success():
    from app.services.cloudinary import get_cloudinary_service
    
    # Mock Cloudinary
    mock_cloudinary = MagicMock()
    mock_cloudinary.upload_images.return_value = ["https://res.cloudinary.com/realtor/image/upload/v12345/listings/img2.jpg"]
    
    # Create listing mock
    fake_listing = FakeListing(id=123, media=[])
    
    service = FakeListingService()
    service.get_listing = MagicMock(return_value=fake_listing)
    service.update_listing = MagicMock(return_value=fake_listing)
    
    test_app = app
    test_app.dependency_overrides.clear()
    
    # Set up overrides
    from app.api.dependencies.tenant import get_tenant_context
    from app.api.dependencies.auth import get_current_user
    from app.repositories.permission_repository import build_permission_db
    from app.services.listing import get_listing_service

    user = make_user()
    
    async def override_tenant_context():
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
    test_app.dependency_overrides[get_listing_service] = lambda: service
    test_app.dependency_overrides[get_cloudinary_service] = lambda: mock_cloudinary

    client = TestClient(test_app)

    response = client.put(
        "/api/v1/listings/123/uploadimage",
        files=[("files", ("test_image.jpg", b"fake_image_content", "image/jpeg"))]
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    
    # Verify Cloudinary was called
    mock_cloudinary.upload_images.assert_called_once()
    
    # Verify service update_listing was called with appended media list
    service.update_listing.assert_called_once()
    called_update_data = service.update_listing.call_args[0][2]
    assert len(called_update_data.media) == 1
    assert called_update_data.media[0]["url"] == "https://res.cloudinary.com/realtor/image/upload/v12345/listings/img2.jpg"


def test_list_listings_sorting():
    service = FakeListingService()
    client = client_with_overrides(service=service)

    response = client.get("/api/v1/listings?sort_by=price&sort_order=asc")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert service.calls[0][0] == "list"
    assert service.calls[0][2]["sort_by"] == "price"
    assert service.calls[0][2]["sort_order"] == "asc"


def test_list_listings_invalid_sorting():
    client = client_with_overrides()

    response = client.get("/api/v1/listings?sort_by=invalid_column")
    assert response.status_code == 422

    response = client.get("/api/v1/listings?sort_order=invalid_order")
    assert response.status_code == 422
