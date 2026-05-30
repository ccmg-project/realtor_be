from app.database.session import SessionLocal
from app.models.listing import Listing
from app.utils.location_mapper import location_mapper

def migrate_locations():
    db = SessionLocal()
    try:
        listings = db.query(Listing).all()
        updated_count = 0
        failed_count = 0
        
        for listing in listings:
            loc = listing.location_json or {}
            
            # Lấy địa chỉ cũ (có thể đang dùng key 'province' hoặc 'province_name')
            p = loc.get("province") or loc.get("province_name")
            d = loc.get("district") or loc.get("district_name")
            w = loc.get("ward") or loc.get("ward_name")
            
            street = loc.get("street")
            detail = loc.get("detail")
            
            if not p:
                continue
                
            # Dùng LocationMapper để tra ra chuẩn mã Code + Name
            mapped = location_mapper.match_location(p, d, w)
            if mapped:
                # Build address_text từ *_name trước khi strip
                parts = [detail, street, mapped.get("ward_name"), mapped.get("district_name"), mapped.get("province_name")]
                parts = [x for x in parts if x]
                listing.address_text = ", ".join(map(str, parts))

                # Strip *_name — chỉ lưu *_code, street, detail vào DB
                _NAME_KEYS = {"province_name", "district_name", "ward_name"}
                clean_mapped = {k: v for k, v in mapped.items() if k not in _NAME_KEYS}
                if street: clean_mapped["street"] = street
                if detail: clean_mapped["detail"] = detail

                listing.location_json = clean_mapped
                updated_count += 1
            else:
                print(f"Failed to map: {p} - {d} - {w} (Listing ID: {listing.id})")
                failed_count += 1
                
        db.commit()
        print(f"Migrated {updated_count} listings. Failed {failed_count}.")
    finally:
        db.close()

if __name__ == "__main__":
    migrate_locations()
