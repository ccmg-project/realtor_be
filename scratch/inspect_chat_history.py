import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.database import get_session
from app.models.chat import ChatMessage

def inspect_db():
    with get_session() as session:
        # Retrieve the last 100 messages
        msgs = session.query(ChatMessage).order_by(ChatMessage.created_at.desc()).limit(100).all()
        
        # Group by session_id
        from collections import defaultdict
        sessions = defaultdict(list)
        for m in msgs:
            sessions[m.session_id].append(m)
            
        print(f"Total sessions: {len(sessions)}")
        for sess_id in sorted(sessions.keys(), reverse=True):
            print(f"\n=================== SESSION {sess_id} ===================")
            # sort chronologically
            for m in sorted(sessions[sess_id], key=lambda x: x.created_at):
                sender = m.sender_type
                content = m.content
                meta = m.meta_data or {}
                intent = meta.get("intent", "N/A")
                intent_conf = meta.get("intent_confidence", "N/A")
                has_listings = "context_listings" in meta
                
                print(f"[{m.created_at}] {sender}: '{content}'")
                print(f"   => intent='{intent}' (conf={intent_conf}), has_listings={has_listings}")
                if has_listings:
                    listings = meta.get("context_listings", [])
                    print(f"   => Listings count: {len(listings)}")

if __name__ == "__main__":
    inspect_db()
