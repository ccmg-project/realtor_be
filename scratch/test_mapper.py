from app.utils.location_mapper import location_mapper

test_cases = [
    ("Hồ Chí Minh", "Quận 1", "Phường Bến Nghé"),
    ("Tp hcm", "Q. 1", "Bến nghé"),
    ("Thành phố Hồ chí Minh", "q1", "p. bến nghé"),
    ("Hồ Chí Minh", "Quận 2", "Thỏo Điền"), # Typo in ward
    ("Hà Nội", "Cầu Giấy", "Dịch Vọng"),
    ("Hồ Chí Minh", "Quận XYZ", "Phường ABC"), # Invalid
]

for p, d, w in test_cases:
    print(f"\n--- Testing: {p} | {d} | {w} ---")
    res = location_mapper.match_location(p, d, w)
    if res:
        print("MATCHED:")
        print(f" Province: {res.get('province_name')} ({res.get('province_code')})")
        print(f" District: {res.get('district_name')} ({res.get('district_code')})")
        print(f" Ward:     {res.get('ward_name')} ({res.get('ward_code')})")
    else:
        print("FAILED to match.")
