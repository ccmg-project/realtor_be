import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')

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
from app.models import User
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate
from app.orchestrator.chat_state import ChatOrchestrationState

async def run_test():
    with get_session() as session:
        user = session.get(User, 1)
        if not user:
            user = session.query(User).first()
            if not user:
                print("No user found in DB!")
                return
        user.tenant_id = 1
        
        chat_db = ChatDatabaseService(session)
        client_db = ClientDatabaseService(session)
        listing_db = ListingDatabaseService(session)
        search_db = SearchDatabaseService(session)
        audit_db = AuditDatabaseService(session)
        
        client_service = ClientService(client_db)
        search_service = SearchService(listing_db, search_db)
        chat_service = ChatService(chat_db, client_service, search_service, audit_db)
        
        print("Creating session...")
        payload = ChatSessionCreate(title="Stream Test Session", client_id=None, context_json={})
        chat_session = chat_service.create_session(user, payload)
        
        # We want to test running the LangGraph with astream_events.
        orchestrator = chat_service.orchestrator
        graph = orchestrator.graph
        
        state = ChatOrchestrationState(
            session_id=chat_session.id,
            tenant_id=chat_session.tenant_id,
            broker_user_id=chat_session.broker_user_id,
            client_id=chat_session.client_id,
            message_text="Chào bạn, tôi muốn tìm hiểu thông tin",
            user_message_id=None,
        )
        
        print("\n--- Starting astream_events run ---")
        try:
            async for event in graph.astream_events(state, version="v2"):
                event_type = event["event"]
                name = event["name"]
                node = event["metadata"].get("langgraph_node")
                
                print(f"Event: {event_type} | Name: {name} | Node: {node}")
                if event_type == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    token = getattr(chunk, "content", "")
                    print(f"  [STREAM TOKEN]: {repr(token)}")
                elif event_type == "on_chain_end" and name == "LangGraph":
                    output = event["data"].get("output")
                    print(f"  [CHAIN END OUTPUT]: {output}")
        except Exception as e:
            print(f"Error during streaming: {e}")
        
        # Cleanup
        session.delete(chat_session)
        session.commit()
        print("Done.")

if __name__ == "__main__":
    asyncio.run(run_test())
