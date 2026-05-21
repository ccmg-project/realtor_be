import sys
import time
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.database import get_session
from app.repositories.chat_repository import ChatDatabaseService
from app.repositories.client_repository import ClientDatabaseService
from app.repositories.listing_repository import ListingDatabaseService
from app.repositories.search_repository import SearchDatabaseService
from app.repositories.audit_repository import AuditDatabaseService
from app.services.chat import ChatService
from app.services.client import ClientService
from app.services.search import SearchService
from app.models import User, ChatSession
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate

def run_test():
    with get_session() as session:
        # Fetch user 1
        user = session.get(User, 1)
        if not user:
            print("User 1 not found!")
            user = session.query(User).first()
            if not user:
                print("No user found in DB!")
                return
        
        user.tenant_id = 1
        print(f"Running chat orchestrator test as User {user.id} (tenant_id: {user.tenant_id})")
        
        # Initialize services
        chat_db = ChatDatabaseService(session)
        client_db = ClientDatabaseService(session)
        listing_db = ListingDatabaseService(session)
        search_db = SearchDatabaseService(session)
        audit_db = AuditDatabaseService(session)
        
        client_service = ClientService(client_db)
        search_service = SearchService(listing_db, search_db)
        chat_service = ChatService(chat_db, client_service, search_service, audit_db)
        
        # Find or create chat session
        chat_session = session.query(ChatSession).filter_by(
            broker_user_id=user.id,
            tenant_id=user.tenant_id,
            status="active"
        ).first()
        
        if not chat_session:
            print("Creating new chat session...")
            payload = ChatSessionCreate(
                title="Test Session",
                client_id=None,
                context_json={}
            )
            chat_session = chat_service.create_session(user, payload)
        
        print(f"Using Chat Session ID: {chat_session.id}")
        
        # Run orchestrator 3 times
        for run in range(1, 4):
            print(f"\n--- [RUN {run}] Sending message ---")
            message_payload = ChatMessageCreate(
                session_id=chat_session.id,
                message_type="text",
                content="Tìm giúp tôi nhà tầm 7 tỷ ở Bình Tân có 4 phòng ngủ",
                meta_data={}
            )
            t0 = time.perf_counter()
            response_msg = chat_service.orchestrate_message(user, message_payload)
            t1 = time.perf_counter()
            print(f"Run {run} completed in {t1 - t0:.3f}s")
            
            # Print response summary safely
            resp_safe = response_msg.content.encode('ascii', 'backslashreplace').decode('ascii')
            print(f"Response snippet: {resp_safe[:100]}...")

            meta = response_msg.meta_data or {}
            steps = meta.get("steps", [])
            print("Steps:")
            for s in steps:
                step_name = s.get('step', '')
                step_lat = s.get('latency_ms', 0)
                print(f"  - {step_name}: {step_lat}ms")

if __name__ == "__main__":
    run_test()
