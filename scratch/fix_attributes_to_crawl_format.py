import random
from app.database.session import get_session
from app.models.listing import Listing

realistic_tags = ["Ô tô", "Dòng tiền", "Kinh doanh", "Mặt phố", "Thang máy", "Góc 2 mặt tiền", "Nở hậu"]

with get_session() as session:
    listings = session.query(Listing).all()
    updated_count = 0
    
    for listing in listings:
        # 1. Fix Attributes
        old_attr = listing.attributes or {}
        new_attr = {
            "front": random.choice([3, 4, 4.5, 5, 6, 8, 10]),
            "room": old_attr.get("bedrooms", random.randint(1, 5)),
            "toilet": old_attr.get("bathrooms", random.randint(1, 4)),
            "floor": random.randint(1, 6)
        }
        listing.attributes = new_attr
        
        # 2. Fix Tags
        num_tags = random.randint(1, 4)
        listing.tags = random.sample(realistic_tags, num_tags)
        
        updated_count += 1
        
    session.commit()
    print(f"Successfully normalized attributes and tags for {updated_count} listings.")
