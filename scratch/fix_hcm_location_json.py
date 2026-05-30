import random
from app.database.session import get_session
from app.models.listing import Listing

hcm_districts = {
    "Quận 1": ["Phường Bến Nghé", "Phường Bến Thành", "Phường Đa Kao"],
    "Quận 3": ["Phường 1", "Phường 2", "Phường 3", "Phường 4"],
    "Quận 7": ["Phường Tân Phong", "Phường Tân Quy", "Phường Tân Phú"],
    "Quận Tân Bình": ["Phường 2", "Phường 4", "Phường 12"],
    "Quận Gò Vấp": ["Phường 3", "Phường 5", "Phường 10"],
    "TP. Thủ Đức": ["Phường Thảo Điền", "Phường An Phú", "Phường Linh Trung"]
}

with get_session() as session:
    listings = session.query(Listing).all()
    updated_count = 0
    
    for listing in listings:
        district_name = random.choice(list(hcm_districts.keys()))
        ward_name = random.choice(hcm_districts[district_name])
        street_number = f"Số {random.randint(1, 999)}"
        street_name = f"Đường số {random.randint(1, 50)}"
        
        # Create a completely new dict to ensure SQLAlchemy detects the change
        new_loc = {
            "province_name": "Thành phố Hồ Chí Minh",
            "province_code": "79",  # HCM code
            "district_name": district_name,
            "ward_name": ward_name,
            "street": street_name,
            "detail": f"{street_number} {street_name}"
        }
        
        listing.location_json = new_loc
        listing.address_text = f"{street_number} {street_name}, {ward_name}, {district_name}, Thành phố Hồ Chí Minh"
        
        updated_count += 1

    session.commit()
    print(f"Successfully separated and updated {updated_count} listings to HCM.")
