import sys
import random
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.database import get_session
from app.models import Listing

HCMC_DISTRICTS = {
    "Quận 1": ["Phường Bến Nghé", "Phường Bến Thành", "Phường Đa Kao", "Phường Phạm Ngũ Lão", "Phường Nguyễn Thái Bình"],
    "Quận 2": ["Phường Thảo Điền", "Phường An Phú", "Phường Bình An", "Phường Bình Trưng Tây", "Phường Thủ Thiêm"],
    "Quận 3": ["Phường 1", "Phường 2", "Phường 3", "Phường 4", "Phường 5", "Phường Võ Thị Sáu"],
    "Quận 4": ["Phường 1", "Phường 2", "Phường 3", "Phường 4", "Phường 6", "Phường 8"],
    "Quận 5": ["Phường 1", "Phường 2", "Phường 3", "Phường 4", "Phường 5"],
    "Quận 6": ["Phường 1", "Phường 2", "Phường 3", "Phường 4", "Phường 5"],
    "Quận 7": ["Phường Tân Phong", "Phường Tân Quy", "Phường Phú Mỹ", "Phường Tân Phú", "Phường Bình Thuận"],
    "Quận 10": ["Phường 1", "Phường 2", "Phường 3", "Phường 4", "Phường 12", "Phường 14"],
    "Quận Phú Nhuận": ["Phường 1", "Phường 2", "Phường 3", "Phường 4", "Phường 5"],
    "Quận Bình Thạnh": ["Phường 1", "Phường 2", "Phường 3", "Phường 5", "Phường 11", "Phường 12", "Phường 22"],
    "Quận Tân Bình": ["Phường 1", "Phường 2", "Phường 3", "Phường 4", "Phường 10", "Phường 12"],
}

STREETS = [
    "Lê Lợi", "Nguyễn Huệ", "Trần Hưng Đạo", "Hai Bà Trưng", "Nguyễn Đình Chiểu", 
    "Điện Biên Phủ", "Nguyễn Thị Minh Khai", "Cách Mạng Tháng Tám", "Pasteur", "Nam Kỳ Khởi Nghĩa"
]

def update_db():
    with get_session() as session:
        listings = session.query(Listing).all()
        updated = 0
        for listing in listings:
            district = random.choice(list(HCMC_DISTRICTS.keys()))
            ward = random.choice(HCMC_DISTRICTS[district])
            street = random.choice(STREETS)
            street_num = random.randint(1, 999)
            
            address_text = f"{street_num} {street}, {ward}, {district}, Thành phố Hồ Chí Minh"
            listing.address_text = address_text
            
            loc = listing.location_json or {}
            if isinstance(loc, str):
                import json
                try:
                    loc = json.loads(loc)
                except:
                    loc = {}
            loc["province"] = "Thành phố Hồ Chí Minh"
            loc["district"] = district
            loc["ward"] = ward
            loc["street"] = street
            loc["number"] = str(street_num)
            listing.location_json = loc
            
            updated += 1
            if updated % 100 == 0:
                session.flush()
                
        session.commit()
        print(f"Updated {updated} listings to have HCMC addresses in Database.")

        # Sync Qdrant if there's any listing
        if updated > 0:
            try:
                from qdrant_client import QdrantClient
                from qdrant_client.http.models import PointStruct
                from app.core.config import get_settings
                from app.orchestrator.embedding import EmbeddingService
                
                print("Syncing updated listings to Qdrant...")
                settings = get_settings()
                qdrant_url = settings.qdrant_url or "http://localhost:6333"
                qdrant_api_key = settings.qdrant_api_key or None
                collection_name = "listings_semantic"
                
                q_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
                embed_service = EmbeddingService.get_instance()
                
                points = []
                for listing in listings:
                    text_parts = [
                        listing.title or "",
                        listing.description or "",
                        f"Address: {listing.address_text}"
                    ]
                    if listing.tags:
                        text_parts.append(f"Tags: {', '.join(listing.tags)}")
                    
                    text_to_embed = "\n".join(text_parts)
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
                
                # Upsert in batches of 50
                batch_size = 50
                for i in range(0, len(points), batch_size):
                    batch = points[i:i+batch_size]
                    q_client.upsert(
                        collection_name=collection_name,
                        points=batch
                    )
                print(f"Successfully synced {len(points)} listings to Qdrant.")
            except Exception as e:
                print(f"Error syncing to Qdrant: {e}")

def update_normalized_json():
    # Also update normalized-data.json just in case user re-imports
    json_path = ROOT_DIR / "reference" / "normalized-data.json"
    if not json_path.exists():
        return
        
    import json
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    for item in data:
        district = random.choice(list(HCMC_DISTRICTS.keys()))
        ward = random.choice(HCMC_DISTRICTS[district])
        street = random.choice(STREETS)
        street_num = random.randint(1, 999)
        
        address_text = f"{street_num} {street}, {ward}, {district}, Thành phố Hồ Chí Minh"
        item["address_text"] = address_text
        
        loc = item.get("location_json", {})
        loc["province"] = "Thành phố Hồ Chí Minh"
        loc["district"] = district
        loc["ward"] = ward
        loc["street"] = street
        loc["number"] = str(street_num)
        item["location_json"] = loc
        
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Updated {len(data)} records in normalized-data.json")

if __name__ == "__main__":
    update_db()
    update_normalized_json()
