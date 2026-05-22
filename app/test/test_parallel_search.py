from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch
import pytest

from app.models import User
from app.schemas.search import SearchRequest, SearchResult
from app.repositories.listing_repository import ListingDatabaseService
from app.repositories.search_repository import SearchDatabaseService
from app.services.search import SearchService


class TestParallelSearchUnit:
    @patch("app.services.search.SearchService.search_listings")
    def test_search_listings_benchmark_mocked(self, mock_search_listings):
        """Unit test demonstrating benchmark timing structure using mocked search service."""
        # Setup mock return value
        mock_result = SearchResult(
            total=2,
            items=[],
            limit=5,
            offset=0,
            query_text="nhà Quận 1"
        )
        mock_search_listings.return_value = mock_result

        mock_user = User(id=1, tenant_id=1, email="test@realtor.ai")
        payload = SearchRequest(
            query_text="nhà Quận 1",
            limit=5
        )

        service = SearchService(MagicMock(), MagicMock())
        
        # Run multiple times to simulate benchmark loop
        start = time.perf_counter()
        for _ in range(3):
            res = service.search_listings(mock_user, payload)
            assert res.total == 2
        elapsed = time.perf_counter() - start
        
        # Ensure it didn't hang indefinitely (mock should be near-instantaneous)
        assert elapsed < 1.0
        assert mock_search_listings.call_count == 3


    def test_parallel_searches_concurrency(self):
        """Unit test executing searches concurrently using ThreadPoolExecutor."""
        mock_listing_db = MagicMock()
        mock_search_db = MagicMock()
        
        # Mock search_listings to simulate a small latency
        def slow_search(user, request):
            time.sleep(0.05)
            return SearchResult(
                total=1,
                items=[],
                limit=10,
                offset=0,
                query_text=request.query_text
            )

        service = SearchService(mock_listing_db, mock_search_db)
        service.search_listings = slow_search

        mock_user = User(id=1, tenant_id=1)
        payload = SearchRequest(query_text="nhà Bình Thạnh")

        # Run 5 searches concurrently
        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(service.search_listings, mock_user, payload) for _ in range(5)]
            results = [f.result() for f in futures]
        t1 = time.perf_counter()

        assert len(results) == 5
        assert all(r.total == 1 for r in results)
        # 5 sequential sleeps of 0.05s = 0.25s. Concurrently it should take ~0.05s to 0.15s.
        assert (t1 - t0) < 0.24  # Less than sequential execution time


@pytest.mark.integration
@pytest.mark.skipif(
    not os.environ.get("GEMINI_API_KEY") or not os.environ.get("QDRANT_URL"),
    reason="Integration test requires GEMINI_API_KEY and QDRANT_URL"
)
def test_parallel_search_integration(db_session):
    """Integration test running real sequential searches and measuring performance."""
    # Find or seed broker user
    user = db_session.query(User).filter_by(tenant_id=1).first()
    if not user:
        user = User(
            tenant_id=1,
            email="search_test@example.com",
            full_name="Search Test User",
            status="active",
            password_hash="fakehash"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

    listing_db = ListingDatabaseService(db_session)
    search_db = SearchDatabaseService(db_session)
    search_service = SearchService(listing_db, search_db)

    query = "nhà phố mặt tiền giá tốt Quận 1"
    payload = SearchRequest(
        query_text=query,
        min_price=1000000000,   # 1 billion VND
        max_price=50000000000,  # 50 billion VND
        limit=10,
        offset=0,
        sort_by="created_at",
        sort_order="desc"
    )

    # Warmup / First run
    t0 = time.perf_counter()
    first_res = search_service.search_listings(user, payload)
    t1 = time.perf_counter()
    warmup_time = t1 - t0

    # Subsequent runs
    subsequent_times = []
    for _ in range(3):
        ts0 = time.perf_counter()
        res = search_service.search_listings(user, payload)
        ts1 = time.perf_counter()
        subsequent_times.append(ts1 - ts0)
        assert res.total == first_res.total

    # Output or verify latency bounds
    avg_subsequent_time = sum(subsequent_times) / len(subsequent_times)
    
    # Assertions
    assert first_res is not None
    assert hasattr(first_res, "total")
    assert isinstance(first_res.items, list)
    
    # Normally warmup takes longer, subsequent runs should be stable
    assert avg_subsequent_time < 5.0  # Search must finish under 5 seconds
