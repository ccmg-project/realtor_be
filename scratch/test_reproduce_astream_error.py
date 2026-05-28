import asyncio
import sys
import traceback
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
from app.schemas.chat import ChatMessageCreate

async def run_reproduction():
    with get_session() as session:
        user = session.query(User).filter(User.email == "broker@realtor.ai").first()
        if not user:
            print("No broker found in DB!")
            return
        
        chat_db = ChatDatabaseService(session)
        client_db = ClientDatabaseService(session)
        listing_db = ListingDatabaseService(session)
        search_db = SearchDatabaseService(session)
        audit_db = AuditDatabaseService(session)
        
        client_service = ClientService(client_db)
        search_service = SearchService(listing_db, search_db)
        chat_service = ChatService(chat_db, client_service, search_service, audit_db)
        
        payload = ChatMessageCreate(
            session_id=1,
            content="Chào bạn, tôi muốn tìm hiểu thông tin",
            stream=True
        )
        
        print("Running orchestrate_message_stream...")
        try:
            async for chunk in chat_service.orchestrate_message_stream(user, payload):
                print(f"Chunk: {chunk.strip()}")
        except Exception as e:
            print(f"Caught exception in main caller:")
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_reproduction())
