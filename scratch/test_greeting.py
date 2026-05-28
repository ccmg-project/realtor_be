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
        user = session.get(User, 1)
        if not user:
            user = session.query(User).first()
            if not user:
                print("No user found in DB!")
                return
        user.tenant_id = 1
        
        # Initialize services
        chat_db = ChatDatabaseService(session)
        client_db = ClientDatabaseService(session)
        listing_db = ListingDatabaseService(session)
        search_db = SearchDatabaseService(session)
        audit_db = AuditDatabaseService(session)
        
        client_service = ClientService(client_db)
        search_service = SearchService(listing_db, search_db)
        chat_service = ChatService(chat_db, client_service, search_service, audit_db)
        
        # Create a brand new session for a clean test
        print("Creating brand new session...")
        payload = ChatSessionCreate(
            title="Greeting Test Session",
            client_id=None,
            context_json={}
        )
        chat_session = chat_service.create_session(user, payload)
        print(f"Session created with ID: {chat_session.id}")
        
        # Test 1: Simple greeting 'Chào bạn'
        print("\n=== Test 1: Simple greeting 'Chào bạn' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="Chào bạn",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 2: Punctuation greeting 'chào bạn!'
        print("\n=== Test 2: Punctuation greeting 'chào bạn!' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="chào bạn!",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 3: Greeting 'Chào ad'
        print("\n=== Test 3: Greeting 'Chào ad' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="Chào ad",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 4: Greeting 'chào bạn, mình muốn hỏi chút'
        print("\n=== Test 4: Greeting 'chào bạn, mình muốn hỏi chút' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="chào bạn, mình muốn hỏi chút",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 5: Conversational query 'Bạn tên là gì?'
        print("\n=== Test 5: Conversational query 'Bạn tên là gì?' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="Bạn tên là gì?",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 6: Conversational query 'Bạn là ai?'
        print("\n=== Test 6: Conversational query 'Bạn là ai?' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="Bạn là ai?",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 7: Non-accented greeting 'chao ban'
        print("\n=== Test 7: Non-accented greeting 'chao ban' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="chao ban",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 8: Non-accented greeting 'xin chao'
        print("\n=== Test 8: Non-accented greeting 'xin chao' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="xin chao",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 9: Thank you 'cảm ơn'
        print("\n=== Test 9: Thank you 'cảm ơn' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="cảm ơn",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Test 10: Non-accented thank you 'cam on'
        print("\n=== Test 10: Non-accented thank you 'cam on' ===")
        msg_payload = ChatMessageCreate(
            session_id=chat_session.id,
            message_type="text",
            content="cam on",
            meta_data={}
        )
        resp = chat_service.orchestrate_message(user, msg_payload)
        print(f"Intent: {resp.meta_data.get('intent')} (confidence: {resp.meta_data.get('intent_confidence')})")
        print(f"Response: {resp.content}")

        # Cleanup
        session.delete(chat_session)
        session.commit()
        print("\nSession cleaned up.")

if __name__ == "__main__":
    run_test()
