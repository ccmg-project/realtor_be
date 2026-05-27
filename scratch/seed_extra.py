import random
from app.database.session import get_session
from app.models.listing import Listing
from app.models.client import Client
from app.models.user import User

with get_session() as session:
    broker = session.query(User).filter(User.email == 'broker@realtor.ai').first()
    if not broker:
        broker = session.query(User).first()

    tenant_id = broker.tenant_id

    # Add 20 Listings
    districts = ['Quận 1', 'Quận 2', 'Quận 3', 'Quận 7', 'Bình Thạnh', 'Phú Nhuận', 'Thủ Đức', 'Gò Vấp', 'Tân Bình']
    property_types = ['apartment', 'house', 'villa', 'land']
    statuses = ['published', 'draft', 'sold', 'rented']
    listing_types = ['sale', 'rent']

    for i in range(30):
        prop_type = random.choice(property_types)
        district = random.choice(districts)
        title = f"{'Căn hộ' if prop_type == 'apartment' else 'Nhà phố' if prop_type == 'house' else 'Biệt thự' if prop_type == 'villa' else 'Đất nền'} cao cấp tại {district}"
        
        l = Listing(
            tenant_id=tenant_id,
            created_by=broker.id,
            updated_by=broker.id,
            owner_user_id=broker.id,
            title=f"{title} - Mẫu {i+1}",
            description="Bất động sản vị trí cực đẹp, khu dân cư an ninh, tiện ích xung quanh đầy đủ, sổ hồng riêng, công chứng ngay trong ngày.",
            price=random.randint(2, 20) * 1000000000,
            area=random.randint(40, 200),
            listing_type=random.choice(listing_types),
            property_type=prop_type,
            status=random.choice(statuses),
            address_text=f"{random.randint(1, 200)} Đường số {random.randint(1, 20)}, {district}, TP.HCM",
            geo={},
            tags=["hot", "seed", district.replace(' ', '').lower()],
            attributes={"bedrooms": random.randint(1, 5), "bathrooms": random.randint(1, 4)},
            media=[],
            source_type="manual",
            source_ref=f"seed-listing-extra-{i+1}",
            view_count=random.randint(0, 150)
        )
        session.add(l)

    # Add 30 Clients
    ho = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Hoàng', 'Vũ', 'Đặng', 'Bùi']
    dem = ['Văn', 'Thị', 'Thanh', 'Minh', 'Hải', 'Gia', 'Hồng']
    ten = ['A', 'B', 'C', 'D', 'Hùng', 'Dũng', 'Linh', 'Lan', 'Hoa', 'Tú', 'Khang']
    statuses_c = ['new', 'qualified', 'contacted', 'closed', 'archived']
    
    for i in range(30):
        full_name = f"{random.choice(ho)} {random.choice(dem)} {random.choice(ten)}"
        c = Client(
            tenant_id=tenant_id,
            broker_user_id=broker.id,
            full_name=full_name,
            phone=f"09{''.join([str(random.randint(0,9)) for _ in range(8)])}",
            email=f"client_{i+100}@example.com",
            customer_type=random.choice(["buyer", "seller", "renter", "landlord"]),
            goal_type=random.choice(["buy", "sell", "rent", "lease"]),
            status=random.choice(statuses_c),
            summary="Khách hàng tiềm năng lấy từ chiến dịch FB Ads đợt 2.",
            preference_json={"districts": [random.choice(districts)], "budget_max": random.randint(3, 15) * 1000000000},
            interaction_json={"events": []}
        )
        session.add(c)

    session.commit()
    print("Thêm dữ liệu mẫu (30 Listings, 30 Clients) thành công!")
