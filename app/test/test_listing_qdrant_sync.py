from __future__ import annotations

from unittest.mock import MagicMock, patch
import pytest

from app.models.listing import Listing
from app.models.user import User
from app.schemas.listing import ListingCreate, ListingImportRequest, ListingImportItem
from app.services.listing import ListingService


@pytest.fixture()
def mock_db():
    db = MagicMock()
    # Mock create_import_job to return a fake import job
    fake_job = MagicMock()
    fake_job.id = 100
    fake_job.tenant_id = 1
    fake_job.created_by = 1
    fake_job.source_type = "json"
    fake_job.status = "pending"
    fake_job.file_url = None
    fake_job.result_json = {}
    fake_job.error_message = None
    db.create_import_job.return_value = fake_job
    return db


@pytest.fixture()
def mock_audit_db():
    return MagicMock()


@pytest.fixture()
def listing_service(mock_db, mock_audit_db):
    return ListingService(mock_db, mock_audit_db)


@pytest.fixture()
def fake_user():
    user = MagicMock(spec=User)
    user.id = 1
    user.tenant_id = 1
    user.role = MagicMock()
    user.role.code = "TENANT_ADMIN"
    return user


@patch("app.core.config.get_settings")
@patch("qdrant_client.QdrantClient")
@patch("app.orchestrator.embedding.EmbeddingService.get_instance")
def test_create_listing_syncs_to_qdrant_success(
    mock_embed_get, mock_qdrant_cls, mock_get_settings, listing_service, fake_user, mock_db
):
    # Setup settings mock
    mock_settings = MagicMock()
    mock_settings.qdrant_url = "http://localhost:6333"
    mock_settings.qdrant_api_key = "test_key"
    mock_get_settings.return_value = mock_settings

    # Setup Embedding mock
    mock_embed = MagicMock()
    mock_embed.dimension = 768
    mock_embed.encode_single.return_value = [0.1] * 768
    mock_embed_get.return_value = mock_embed

    # Setup QdrantClient mock
    mock_qdrant = MagicMock()
    # Mock get_collections to return no collections, prompting creation
    mock_collections_res = MagicMock()
    mock_collections_res.collections = []
    mock_qdrant.get_collections.return_value = mock_collections_res
    mock_qdrant_cls.return_value = mock_qdrant

    # Setup Database Service mock to return a listing
    listing_data = {
        "id": 42,
        "tenant_id": 1,
        "title": "Biệt thự Thủ Đức",
        "description": "Biệt thự mini có hồ bơi",
        "address_text": "Linh Trung, Thủ Đức",
        "tags": ["hồ bơi", "sân vườn"],
        "price": 5000000000.0,
        "area": 120.0,
        "listing_type": "sale",
        "property_type": "house",
        "status": "active",
    }
    mock_listing = MagicMock(spec=Listing, **listing_data)
    mock_db.create.return_value = mock_listing

    # Call service
    create_schema = ListingCreate(
        title="Biệt thự Thủ Đức",
        description="Biệt thự mini có hồ bơi",
        address_text="Linh Trung, Thủ Đức",
        tags=["hồ bơi", "sân vườn"],
        price=5000000000.0,
        area=120.0,
        listing_type="sale",
        property_type="house",
        status="active",
    )
    result = listing_service.create_listing(fake_user, create_schema)

    # Asserts
    assert result == mock_listing
    mock_qdrant_cls.assert_called_once_with(url="http://localhost:6333", api_key="test_key")
    mock_qdrant.get_collections.assert_called_once()
    mock_qdrant.create_collection.assert_called_once()
    mock_embed.encode_single.assert_called_once_with("Biệt thự Thủ Đức\nBiệt thự mini có hồ bơi\nAddress: Linh Trung, Thủ Đức\nTags: hồ bơi, sân vườn")
    
    # Check upsert call
    mock_qdrant.upsert.assert_called_once()
    upsert_args, upsert_kwargs = mock_qdrant.upsert.call_args
    assert upsert_kwargs["collection_name"] == "listings_semantic"
    points = upsert_kwargs["points"]
    assert len(points) == 1
    assert points[0].id == 42
    assert points[0].vector == [0.1] * 768
    assert points[0].payload == {
        "listing_id": 42,
        "tenant_id": 1,
        "title": "Biệt thự Thủ Đức",
    }


@patch("app.core.config.get_settings")
@patch("qdrant_client.QdrantClient")
@patch("app.orchestrator.embedding.EmbeddingService.get_instance")
def test_import_listings_syncs_to_qdrant_success(
    mock_embed_get, mock_qdrant_cls, mock_get_settings, listing_service, fake_user, mock_db
):
    # Setup settings mock
    mock_settings = MagicMock()
    mock_settings.qdrant_url = "http://localhost:6333"
    mock_settings.qdrant_api_key = "test_key"
    mock_get_settings.return_value = mock_settings

    # Setup Embedding mock
    mock_embed = MagicMock()
    mock_embed.dimension = 768
    mock_embed.encode_single.return_value = [0.2] * 768
    mock_embed_get.return_value = mock_embed

    # Setup QdrantClient mock
    mock_qdrant = MagicMock()
    # Mock collections to already include listings_semantic
    mock_collection_obj = MagicMock()
    mock_collection_obj.name = "listings_semantic"
    mock_collections_res = MagicMock()
    mock_collections_res.collections = [mock_collection_obj]
    mock_qdrant.get_collections.return_value = mock_collections_res
    mock_qdrant_cls.return_value = mock_qdrant

    # Mock _import_row to return created listing id
    from app.schemas.listing import ListingImportRowResult
    row_result = ListingImportRowResult(
        index=0,
        source_ref="ref1",
        status="created",
        listing_id=99,
        message="Listing created from import"
    )
    
    with patch.object(listing_service, "_import_row", return_value=row_result):
        # Mock find_by_ids to return the imported Listing
        mock_listing = MagicMock(spec=Listing, id=99, tenant_id=1, title="Nhà Quận 9", description="Giá rẻ", address_text=None, tags=[])
        mock_db.find_by_ids.return_value = [mock_listing]

        # Call import
        items = [
            {
                "source_ref": "ref1",
                "title": "Nhà Quận 9",
                "description": "Giá rẻ",
                "price": 2000000000.0,
                "area": 50.0,
                "listing_type": "sale",
                "property_type": "house",
                "status": "active",
            }
        ]
        
        # Test direct call to internal _import_items to bypass file reading
        result = listing_service._import_items(fake_user, "json", False, items)

    # Asserts
    assert result.success_rows == 1
    mock_db.find_by_ids.assert_called_once_with([99], 1)
    mock_qdrant.get_collections.assert_called_once()
    mock_qdrant.create_collection.assert_not_called()  # Already exists
    mock_embed.encode_single.assert_called_once_with("Nhà Quận 9\nGiá rẻ")
    mock_qdrant.upsert.assert_called_once()


@patch("app.core.config.get_settings")
@patch("qdrant_client.QdrantClient")
@patch("app.orchestrator.embedding.EmbeddingService.get_instance")
def test_create_listing_resilient_to_qdrant_errors(
    mock_embed_get, mock_qdrant_cls, mock_get_settings, listing_service, fake_user, mock_db
):
    # Setup settings mock
    mock_settings = MagicMock()
    mock_settings.qdrant_url = "http://localhost:6333"
    mock_get_settings.return_value = mock_settings

    # Setup Embedding mock to fail
    mock_embed_get.side_effect = Exception("Google API Error")

    # Setup Database Service mock to return a listing
    mock_listing = MagicMock(spec=Listing, id=42, tenant_id=1, title="Test", description="Test", address_text=None, tags=[])
    mock_db.create.return_value = mock_listing

    # Call service - should NOT raise exception
    create_schema = ListingCreate(
        title="Test",
        description="Test",
        price=1000.0,
        area=10.0,
        listing_type="sale",
        property_type="house",
        status="active",
    )
    
    result = listing_service.create_listing(fake_user, create_schema)

    # Relational database operations should complete successfully
    assert result == mock_listing
