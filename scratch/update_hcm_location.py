from app.database.session import get_session
from app.models.listing import Listing
import random

hcm_districts = [
    "Quận 1", "Quận 2", "Quận 3", "Quận 4", "Quận 5", "Quận 7", "Quận 10",
    "Quận Bình Thạnh", "Quận Phú Nhuận", "Quận Tân Bình", "Quận Gò Vấp", "TP. Thủ Đức"
]

with get_session() as session:
    listings = session.query(Listing).all()
    updated_count = 0
    
    for listing in listings:
        district = random.choice(hcm_districts)
        
        # Ensure location_json is a dict
        loc = listing.location_json or {}
        loc["city"] = "Hồ Chí Minh"
        loc["district"] = district
        
        # We can also update address_text to match
        # usually address_text is "Street, Ward, District, City"
        # We'll just append District and City to make it look realistic
        listing.location_json = loc
        listing.address_text = f"Đường số {random.randint(1, 99)}, Phường {random.randint(1, 15)}, {district}, Hồ Chí Minh"
        
        updated_count += 1

    session.commit()
    print(f"Successfully updated {updated_count} listings to be located in Hồ Chí Minh.")
