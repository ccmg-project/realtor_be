import json
import random
import urllib.request
from app.database.session import get_session
from app.models.listing import Listing
from sqlalchemy import select

def fetch_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode('utf-8'))

print('Fetching location data from API...')
provinces = fetch_json('https://provinces.open-api.vn/api/p/')
selected_provinces = random.sample(provinces, min(5, len(provinces)))

locations = []
for p in selected_provinces:
    p_code = p['code']
    p_name = p['name']
    p_detail = fetch_json(f'https://provinces.open-api.vn/api/p/{p_code}?depth=3')
    wards = []
    for d in p_detail.get('districts', []):
        for w in d.get('wards', []):
            wards.append((w['code'], w['name']))
            
    if wards:
        selected_wards = random.sample(wards, min(3, len(wards)))
        for w_code, w_name in selected_wards:
            locations.append({
                'province_code': str(p_code),
                'province_name': p_name,
                'ward_code': str(w_code),
                'ward_name': w_name,
                'detail': f'Số {random.randint(1, 999)} Nguyễn Văn A'
            })

print(f'Prepared {len(locations)} valid location pairs.')

with get_session() as db:
    listings = db.scalars(select(Listing)).all()
    count = 0
    for l in listings:
        loc = random.choice(locations)
        l.location_json = loc
        l.address_text = f"{loc['detail']}, {loc['ward_name']}, {loc['province_name']}"
        count += 1
        
    db.commit()
    print(f'Successfully updated location_json for {count} listings.')
