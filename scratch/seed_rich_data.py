import random
from datetime import datetime, timedelta
from app.database.session import get_session
from app.models.user import User
from app.models.client import Client
from app.models.chat import ChatSession, ChatMessage
from app.models.audit import ActivityLog
from app.models.search import SearchQuery
from sqlalchemy import select

def seed_rich_data():
    with get_session() as db:
        user = db.scalars(select(User).where(User.email == 'trinhthuong0203@gmail.com')).first()
        if not user:
            user = db.scalars(select(User)).first()
            
        tenant_id = user.tenant_id if user.tenant_id else 1
        
        clients = db.scalars(select(Client)).all()
        client_ids = [c.id for c in clients] if clients else [None]
        
        now = datetime.utcnow()
        
        # 1. Activity Logs (Lịch sử hoạt động)
        activities = []
        actions = ['view_client', 'update_client', 'call_client', 'view_listing', 'export_data', 'login']
        for _ in range(30):
            action = random.choice(actions)
            resource_type = 'client' if 'client' in action else ('listing' if 'listing' in action else 'system')
            resource_id = random.choice(client_ids) if resource_type == 'client' and client_ids[0] else None
            
            log = ActivityLog(
                tenant_id=tenant_id,
                user_id=user.id,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                meta_data={'device': 'Chrome/Mac', 'ip': '192.168.1.100', 'note': 'Thao tác từ Dashboard'},
                created_at=now - timedelta(days=random.randint(0, 10), hours=random.randint(0, 23))
            )
            activities.append(log)
        db.add_all(activities)
        
        # 2. Chat Sessions & Messages (Lịch sử Chat Copilot)
        chat_scenarios = [
            {
                "title": "Tìm căn hộ khu vực Quận 1",
                "summary": "Môi giới nhờ AI tìm căn hộ cho thuê dưới 20 triệu tại Quận 1",
                "messages": [
                    {"sender": "user", "text": "Tìm cho tôi các căn hộ đang cho thuê ở Quận 1, giá dưới 20 triệu."},
                    {"sender": "ai", "text": "Tôi tìm thấy 5 căn hộ phù hợp với yêu cầu của bạn ở Quận 1. Bạn có muốn xem danh sách không?"},
                    {"sender": "user", "text": "Có, hiển thị ra dạng thẻ nhé."},
                    {"sender": "ai", "text": "Đây là danh sách các căn hộ:"}
                ]
            },
            {
                "title": "Tư vấn pháp lý sổ hồng",
                "summary": "Hỏi về thủ tục sang tên sổ hồng năm 2026",
                "messages": [
                    {"sender": "user", "text": "Thủ tục sang tên sổ hồng hiện nay mất bao lâu?"},
                    {"sender": "ai", "text": "Theo quy định mới nhất năm 2026, thủ tục sang tên sổ hồng (chuyển nhượng quyền sử dụng đất) thường mất khoảng 10-15 ngày làm việc kể từ khi nộp đủ hồ sơ hợp lệ tại Văn phòng đăng ký đất đai."},
                    {"sender": "user", "text": "Cần những giấy tờ gì?"},
                    {"sender": "ai", "text": "Bạn cần chuẩn bị: 1. Hợp đồng mua bán công chứng; 2. Sổ hồng bản gốc; 3. CCCD của hai bên; 4. Tờ khai thuế TNCN và lệ phí trước bạ."}
                ]
            },
            {
                "title": "Phân tích khách hàng VIP",
                "summary": "Yêu cầu AI phân tích nhu cầu của khách hàng Trần Văn A",
                "messages": [
                    {"sender": "user", "text": "@Trần Văn A Khách này có vẻ đang do dự, hãy phân tích lịch sử tương tác giúp tôi."},
                    {"sender": "ai", "text": "Dựa trên lịch sử, khách hàng Trần Văn A đã đi xem 3 căn biệt thự nhưng đều chê hướng nhà không hợp tuổi. Họ thuộc Tây Tứ Mệnh. Đề xuất: Hãy lọc các căn có hướng Tây, Tây Bắc, Tây Nam hoặc Đông Bắc."}
                ]
            }
        ]
        
        for idx, scenario in enumerate(chat_scenarios):
            session_time = now - timedelta(days=idx, hours=random.randint(1, 5))
            session = ChatSession(
                tenant_id=tenant_id,
                broker_user_id=user.id,
                client_id=random.choice(client_ids) if client_ids[0] else None,
                title=scenario["title"],
                summary_text=scenario["summary"],
                created_at=session_time,
                updated_at=session_time
            )
            db.add(session)
            db.flush() # to get session.id
            
            msg_time = session_time
            for msg in scenario["messages"]:
                msg_time += timedelta(minutes=random.randint(1, 5))
                chat_msg = ChatMessage(
                    session_id=session.id,
                    sender_type=msg["sender"],
                    sender_user_id=user.id if msg["sender"] == "user" else None,
                    message_type="text",
                    content=msg["text"],
                    created_at=msg_time
                )
                db.add(chat_msg)
                
        # 3. Search Queries (Lịch sử tìm kiếm)
        search_queries = [
            "biệt thự thảo điền có hồ bơi",
            "căn hộ 3PN quận 7 giá dưới 5 tỷ",
            "nhà hẻm xe hơi phú nhuận",
            "shophouse mặt tiền đường nguyễn trãi",
            "đất nền đồng nai sổ đỏ công chứng ngay"
        ]
        
        for q in search_queries:
            sq = SearchQuery(
                tenant_id=tenant_id,
                broker_user_id=user.id,
                query_text=q,
                parsed_filters={"intent": "buy", "location": "ho chi minh"},
                created_at=now - timedelta(days=random.randint(1, 7))
            )
            db.add(sq)
            
        db.commit()
        print('Successfully seeded rich mock data: Activity Logs, Chat Sessions, Search Queries.')

if __name__ == '__main__':
    seed_rich_data()
