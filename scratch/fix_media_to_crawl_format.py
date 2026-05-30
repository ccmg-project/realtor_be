import random
import uuid
from app.database.session import get_session
from app.models.listing import Listing

with get_session() as session:
    listings = session.query(Listing).all()
    updated_count = 0
    
    for listing in listings:
        if not listing.media:
            continue
            
        new_media = []
        for m in listing.media:
            # We want to format it like normalized-data.json
            # Extract the actual URL, it might be in 'url' or 'image'
            img_url = m.get("url") or m.get("image")
            if not img_url:
                continue
                
            # Create the full normalized structure
            normalized_m = {
                "id": str(uuid.uuid4()).replace("-", ""),
                "image": img_url,
                "medium": img_url, # Just fallback to same image for dummy data
                "thumb": img_url,
                "gallery_id": f"gal_{random.randint(100, 999)}",
                "album": f"alb_{random.randint(100, 999)}",
                "category": "5"
            }
            new_media.append(normalized_m)
            
        # Re-assign to force SQLAlchemy to notice the change
        listing.media = new_media
        updated_count += 1
        
    session.commit()
    print(f"Successfully normalized media format for {updated_count} listings.")
