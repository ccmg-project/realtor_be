import sys
import time
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.database import get_session
from app.repositories.listing_repository import ListingDatabaseService
from app.repositories.search_repository import SearchDatabaseService
from app.services.search import SearchService
from app.models import User
from app.schemas.search import SearchRequest

def run_test():
    with get_session() as session:
        # Fetch user with id 1
        user = session.get(User, 1)
        if not user:
            print("User 1 not found!")
            # Find any user
            user = session.query(User).first()
            if not user:
                print("No user found in DB!")
                return
        
        user.tenant_id = 1
        print(f"Running test search as User {user.id} (tenant_id: {user.tenant_id})")
        
        listing_db = ListingDatabaseService(session)
        search_db = SearchDatabaseService(session)
        search_service = SearchService(listing_db, search_db)
        
        query = "nhà phố mặt tiền giá tốt Quận 1"
        payload = SearchRequest(
            query_text=query,
            min_price=1000000000, # 1 billion
            max_price=20000000000, # 20 billion
            limit=10,
            offset=0,
            sort_by="created_at",
            sort_order="desc"
        )
        
        print("Warmup/First run:")
        t0 = time.perf_counter()
        result = search_service.search_listings(user, payload)
        t1 = time.perf_counter()
        print(f"First run time taken: {t1 - t0:.3f}s")

        print("Subsequent runs:")
        for run in range(1, 4):
            t0 = time.perf_counter()
            result = search_service.search_listings(user, payload)
            t1 = time.perf_counter()
            print(f"Run {run} time taken: {t1 - t0:.3f}s")
        
        print(f"Total results: {result.total}")
        for idx, item in enumerate(result.items[:5], 1):
            title_safe = item.title.encode('ascii', 'backslashreplace').decode('ascii')
            addr_safe = (item.address_text or "").encode('ascii', 'backslashreplace').decode('ascii')
            print(f"  {idx}. {title_safe} (Price: {item.price:,} VND, Area: {item.area}m2) - Address: {addr_safe}")

if __name__ == "__main__":
    run_test()
