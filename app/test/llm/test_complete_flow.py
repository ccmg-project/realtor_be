"""Script to test the complete orchestrator chat flow with Mem0 and summary updates."""
from __future__ import annotations

import os
import json
from dotenv import load_dotenv

workspace_root = "d:\\1.University\\DATN"
dotenv_path = os.path.join(workspace_root, ".env")
load_dotenv(dotenv_path)

from app.database.session import SessionLocal
from app.repositories.chat_repository import ChatDatabaseService
from app.repositories.client_repository import ClientDatabaseService
from app.repositories.listing_repository import ListingDatabaseService
from app.repositories.search_repository import SearchDatabaseService
from app.services.chat import ChatService
from app.services.client import ClientService
from app.services.search import SearchService
from app.schemas.chat import ChatSessionCreate, ChatMessageCreate
from app.models.user import User

def main():
    db = SessionLocal()
    try:
        # 1. Fetch a real broker user with a tenant from database
        user = db.query(User).filter(User.tenant_id != None).first()
        if not user:
            from app.models.user import Tenant
            tenant = db.query(Tenant).first()
            if not tenant:
                tenant = Tenant(name="Test Tenant", slug="test-tenant")
                db.add(tenant)
                db.commit()
                db.refresh(tenant)
            user = db.query(User).first()
            if user:
                user.tenant_id = tenant.id
                db.commit()
                db.refresh(user)
            else:
                print("No user found in database. Cannot run test.")
                return
        print(f"Using test user: ID={user.id}, Email={user.email}, Tenant ID={user.tenant_id}")

        # 2. Instantiate services
        chat_db = ChatDatabaseService(db)
        client_db = ClientDatabaseService(db)
        client_service = ClientService(client_db)

        listing_db = ListingDatabaseService(db)
        search_db = SearchDatabaseService(db)
        search_service = SearchService(listing_db, search_db)

        chat_service = ChatService(chat_db, client_service, search_service)

        # 3. Create a chat session
        payload = ChatSessionCreate(title="Test Mem0 Integration Session", client_id=None)
        session = chat_service.create_session(current_user=user, payload=payload)
        print(f"Created chat session: ID={session.id}")

        # 4. Message 1: Provide preferences (this should trigger memory addition)
        msg_payload_1 = ChatMessageCreate(session_id=session.id, content="Khách hàng Nguyễn Văn A thích mua căn hộ 3 phòng ngủ ở Quận 2, budget khoảng 6 tỷ.", message_type="text")
        print("\n--- Sending Message 1 (Adding Memory) ---")
        reply_1 = chat_service.orchestrate_message(current_user=user, payload=msg_payload_1)
        print(f"User: {msg_payload_1.content}")
        print(f"Assistant: {reply_1.content}")
        print(f"Trace Meta: {json.dumps(reply_1.meta_data, ensure_ascii=False, indent=2)}")

        # 5. Message 2: Ask about the preferences (should retrieve the memory)
        msg_payload_2 = ChatMessageCreate(session_id=session.id, content="Anh A thích mua nhà ở đâu và ngân sách bao nhiêu thế?", message_type="text")
        print("\n--- Sending Message 2 (Retrieving Memory) ---")
        reply_2 = chat_service.orchestrate_message(current_user=user, payload=msg_payload_2)
        print(f"User: {msg_payload_2.content}")
        print(f"Assistant: {reply_2.content}")
        print(f"Trace Meta: {json.dumps(reply_2.meta_data, ensure_ascii=False, indent=2)}")

        # 6. Send 8 more messages to trigger the periodic summary update (10 messages total)
        for i in range(3, 11):
            msg_payload = ChatMessageCreate(session_id=session.id, content=f"Tin nhắn test số {i}", message_type="text")
            print(f"\n--- Sending Message {i} ---")
            reply = chat_service.orchestrate_message(current_user=user, payload=msg_payload)
            print(f"User: {msg_payload.content}")
            print(f"Assistant: {reply.content}")
            if "summary.updated" in str(reply.meta_data):
                print(">>> SUCCESS: summary was updated!")
                print(f"New summary: {reply.meta_data}")

        # Refresh session to check updated fields
        db.refresh(session)
        print("\n=== Final Chat Session Fields ===")
        print(f"Summary Text: {session.summary_text}")
        print(f"Context JSON: {session.context_json}")

    finally:
        db.close()

if __name__ == "__main__":
    main()
