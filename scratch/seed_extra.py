import random
from app.database.session import get_session
from app.models.listing import Listing
from app.models.client import Client
from app.models.user import User
from app.utils.location_mapper import location_mapper

# Picsum images - reliable hotlinking
PICSUM_IMAGES = [
    f"https://picsum.photos/seed/house{i}/800/600" for i in range(1, 21)
]

# Districts and Wards of HCM City
HCM_DISTRICTS = [
    ("Quận 1", "Phường Bến Nghé"), 
    ("Quận 3", "Phường Võ Thị Sáu"), 
    ("Quận 7", "Phường Tân Phong"),
    ("Bình Thạnh", "Phường 22"), 
    ("Phú Nhuận", "Phường 9"), 
    ("Thủ Đức", "Phường Thảo Điền"),
    ("Gò Vấp", "Phường 10"), 
    ("Tân Bình", "Phường 2"), 
    ("Bình Tân", "Phường An Lạc"),
]

DIRECTIONS = ["Đông", "Tây", "Nam", "Bắc", "Đông Bắc", "Đông Nam", "Tây Bắc", "Tây Nam"]
LEGAL_STATUSES = ["Sổ đỏ/Sổ hồng", "Hợp đồng mua bán", "Giấy tay", "Đang chờ sổ"]
FURNITURES = ["Cơ bản", "Đầy đủ", "Bàn giao thô", "Nhà trống"]

with get_session() as session:
    broker = session.query(User).filter(User.email == "broker@realtor.ai").first()
    if not broker:
        broker = session.query(User).first()

    tenant_id = broker.tenant_id

    property_types = ["apartment", "house", "villa", "land"]
    statuses = ["active", "draft", "inactive"]
    listing_types = ["sale", "rent"]

    for i in range(30):
        prop_type = random.choice(property_types)
        district_name, ward_name = random.choice(HCM_DISTRICTS)

        type_label = {
            "apartment": "Căn hộ",
            "house": "Nhà phố",
            "villa": "Biệt thự",
            "land": "Đất nền",
        }[prop_type]
        title = f"{type_label} cao cấp tại {district_name}"

        # Map location_json - chỉ lưu *_code (BE standard)
        mapped = location_mapper.match_location("Hồ Chí Minh", district_name, ward_name)
        street = f"Đường số {random.randint(1, 20)}"
        so_nha = str(random.randint(1, 200))

        if mapped:
            # Build address_text from names before stripping
            address_parts = [so_nha, street, mapped.get("ward_name"), mapped.get("district_name"), mapped.get("province_name")]
            address_text = ", ".join(p for p in address_parts if p)

            # Strip *_name — chỉ lưu *_code vào DB
            NAME_KEYS = {"province_name", "district_name", "ward_name"}
            location_json = {k: v for k, v in mapped.items() if k not in NAME_KEYS}
            location_json["street"] = street
            location_json["detail"] = so_nha
        else:
            location_json = {}
            address_text = f"{so_nha} {street}, {district_name}, TP.HCM"

        # Attributes - dùng đúng key chuẩn theo BE (attribute_architecture.md)
        attributes = {
            "room": random.randint(1, 5),
            "toilet": random.randint(1, 4),
            "floor": random.randint(1, 10) if prop_type != "land" else None,
            "front": round(random.uniform(3, 15), 1),
            "road_width": round(random.uniform(4, 20), 1),
            "direction": random.choice(DIRECTIONS),
            "legal_status": random.choice(LEGAL_STATUSES),
            "furniture": random.choice(FURNITURES) if prop_type != "land" else None,
        }
        # Remove None values
        attributes = {k: v for k, v in attributes.items() if v is not None}

        # Media - dùng key "url" chuẩn
        num_images = random.randint(3, 6)
        media = [{"url": url} for url in random.sample(PICSUM_IMAGES, num_images)]

        l = Listing(
            tenant_id=tenant_id,
            created_by=broker.id,
            updated_by=broker.id,
            owner_user_id=broker.id,
            title=f"{title} - Mẫu {i+1}",
            description="Bất động sản vị trí cực đẹp, khu dân cư an ninh, tiện ích xung quanh đầy đủ, sổ hồng riêng, công chứng ngay trong ngày.",
            price=random.randint(2, 20) * 1_000_000_000,
            area=random.randint(40, 200),
            listing_type=random.choice(listing_types),
            property_type=prop_type,
            status=random.choice(statuses),
            address_text=address_text,
            location_json=location_json,
            geo={},
            tags=["hot", "seed", district_name.lower().replace(" ", "")],
            attributes=attributes,
            media=media,
            source_type="manual",
            source_ref=f"seed-listing-extra-{i+1}",
            view_count=random.randint(0, 150),
        )
        session.add(l)

    # ---------------------------------------------------------
    # Add 40 Rich Clients
    # ---------------------------------------------------------
    import datetime
    import unicodedata

    def remove_accents(input_str):
        nfkd_form = unicodedata.normalize('NFKD', input_str)
        return "".join([c for c in nfkd_form if not unicodedata.combining(c)])

    ho = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương"]
    dem_nam = ["Văn", "Thành", "Minh", "Hoàng", "Hữu", "Gia", "Đức", "Trí", "Quang"]
    dem_nu = ["Thị", "Thanh", "Thu", "Ngọc", "Hồng", "Phương", "Kim", "Bích"]
    ten_nam = ["Hùng", "Dũng", "Tâm", "Khang", "Hải", "Tuấn", "Nam", "Việt", "Phong", "Long"]
    ten_nu = ["Lan", "Hoa", "Linh", "Trang", "Mai", "Oanh", "Thảo", "Hương", "Chi", "Nhung"]

    personas = [
        {
            "customer_type": "buyer", "goal_type": "buy",
            "summary_templates": [
                "Vợ chồng trẻ, tìm mua căn hộ 2PN, cần NH hỗ trợ vay 50%. Ưu tiên gần chỗ làm ở {district}.",
                "Khách mua ở thực, tìm nhà phố hẻm xe hơi, an ninh yên tĩnh tại {district}. Tài chính sẵn sàng.",
                "Ba mẹ mua nhà cho con học đại học gần {district}. Chỉ quan tâm chung cư an ninh, có tiện ích."
            ],
            "property_types": ["apartment", "house"],
            "budget_range": (2_000_000_000, 5_000_000_000),
            "area_range": (50, 90)
        },
        {
            "customer_type": "buyer", "goal_type": "buy",
            "summary_templates": [
                "Nhà đầu tư cá mập, săn đất nền và nhà nát tại {district} để phân lô hoặc xây mới.",
                "Khách chuyên đầu tư dòng tiền, tìm toà nhà căn hộ dịch vụ hoặc nhà phố có HĐ thuê sẵn tại {district}.",
                "Khách tìm mua biệt thự nghỉ dưỡng, yêu cầu diện tích lớn, phong thuỷ tốt, mặt tiền đường lớn."
            ],
            "property_types": ["house", "villa", "land"],
            "budget_range": (10_000_000_000, 35_000_000_000),
            "area_range": (100, 300)
        },
        {
            "customer_type": "renter", "goal_type": "rent",
            "summary_templates": [
                "Chủ doanh nghiệp cần thuê mặt bằng mở quán Cafe tại {district}. Yêu cầu mặt tiền, có vỉa hè rộng.",
                "Tìm chung cư cho nhóm bạn sinh viên thuê, yêu cầu nội thất cơ bản, giá sinh viên, gần các trường khu {district}.",
                "Chuyên gia nước ngoài cần thuê căn hộ cao cấp đầy đủ nội thất xịn tại {district}."
            ],
            "property_types": ["apartment", "house"],
            "budget_range": (10_000_000, 50_000_000),
            "area_range": (40, 150)
        },
        {
            "customer_type": "seller", "goal_type": "sell",
            "summary_templates": [
                "Chủ nhà cần bán gấp nhà phố tại {district} để xuất cảnh. Giá chốt nhanh mềm hơn thị trường.",
                "Nhà đầu tư kẹt vốn, ký gửi bán lô đất nền mua từ năm ngoái. Nhờ sale đẩy nhanh.",
                "Cần bán căn hộ đang cho thuê tại {district}. Khách mua có thể tiếp quản luôn HĐ thuê."
            ],
            "property_types": ["apartment", "house", "land"],
            "budget_range": (3_000_000_000, 15_000_000_000),
            "area_range": (50, 200)
        }
    ]

    statuses_c = ["new", "qualified", "contacted", "closed", "archived"]
    events_pool = [
        ("call", "Gọi điện tư vấn dự án mới, khách bắt máy nhưng kêu đang bận, hẹn gọi lại sau."),
        ("call", "Trao đổi 15 phút, khách có vẻ ưng căn nhà phố bên phường Tân Phong. Đã gửi hình qua Zalo."),
        ("note", "Hẹn cafe gặp trực tiếp. Khách chia sẻ tài chính chuẩn bị được 3 tỷ, phần còn lại cần vay NH."),
        ("follow_up", "Dẫn khách đi xem thực tế 2 căn. Chê căn A vì hẻm nhỏ, khá thích căn B nhưng chê hướng Tây nóng."),
        ("email", "Gửi báo giá và tiến độ thanh toán qua email. Chưa thấy phản hồi."),
        ("message", "Nhắn tin Zalo báo có căn mới giảm giá. Khách thả tim."),
    ]

    # Delete existing old dummy clients to keep DB clean
    session.query(Client).filter(Client.email.like('%@example.com')).delete(synchronize_session=False)
    session.flush()

    now = datetime.datetime.now()
    for i in range(40):
        is_male = random.choice([True, False])
        h = random.choice(ho)
        d = random.choice(dem_nam) if is_male else random.choice(dem_nu)
        t = random.choice(ten_nam) if is_male else random.choice(ten_nu)
        full_name = f"{h} {d} {t}"
        
        email_local = f"{remove_accents(t).lower()}.{remove_accents(d).lower()}.{i+100}"
        
        persona = random.choice(personas)
        district_name, _ = random.choice(HCM_DISTRICTS)
        summary = random.choice(persona["summary_templates"]).format(district=district_name)
        
        b_min = random.randint(persona["budget_range"][0], persona["budget_range"][1])
        b_max = b_min + random.randint(500_000_000, 2_000_000_000)
        
        events = []
        for j in range(random.randint(0, 3)):
            past_date = now - datetime.timedelta(days=random.randint(1, 30))
            e_type, e_desc = random.choice(events_pool)
            events.append({
                "type": e_type,
                "content": e_desc,
                "actor_user_id": broker.id,
                "tenant_id": tenant_id,
                "client_id": 0,  # Will be updated in DB script if needed, or ignored since we rely on DB sequence. Wait, seed_extra doesn't set client_id here because it's not committed yet. But pydantic requires it. Since this is just a dict for JSONB, we can set it to 0 or we can do it after commit. Let's set it to 0 and we'll fix it in the DB cleanup script anyway. Actually, let's just set it to 0 for now.
                "created_at": past_date.isoformat()
            })
            
        c = Client(
            tenant_id=tenant_id,
            broker_user_id=broker.id,
            full_name=full_name,
            phone=f"09{''.join([str(random.randint(0,9)) for _ in range(8)])}",
            email=f"{email_local}@example.com",
            customer_type=persona["customer_type"],
            goal_type=persona["goal_type"],
            status=random.choice(statuses_c),
            summary=summary,
            budget_min=b_min,
            budget_max=b_max,
            preference_json={
                "districts": [district_name],
                "property_types": [random.choice(persona["property_types"])],
                "area_min": persona["area_range"][0],
                "room": random.randint(1, 4),
                "direction": random.choice(["Đông", "Tây", "Nam", "Bắc"])
            },
            interaction_json={"events": sorted(events, key=lambda x: x["created_at"])}
        )
        session.add(c)
        session.flush() # flush to get c.id
        
        # update client_id in events now that we have c.id
        updated_events = []
        for e in events:
            e["client_id"] = c.id
            updated_events.append(e)
        c.interaction_json = {"events": updated_events}

    session.commit()
    print("Them du lieu mau (30 Listings, 40 Rich Clients) thanh cong!")
