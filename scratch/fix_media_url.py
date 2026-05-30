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
            # If it has 'image' but not 'url', rename it
            if "image" in m and "url" not in m:
                m["url"] = m.pop("image")
            # For Unsplash URLs or any other, ensure 'url' exists
            new_media.append(m)
            
        listing.media = new_media
        updated_count += 1
        
    session.commit()
    print(f"Successfully fixed media URLs for {updated_count} listings.")
