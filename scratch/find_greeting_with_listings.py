import sys
import re
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.database import get_session
from app.models.chat import ChatMessage

def find_anomalies():
    with get_session() as session:
        # Fetch all messages ordered by session and creation time
        msgs = session.query(ChatMessage).order_by(ChatMessage.session_id, ChatMessage.created_at).all()
        
        anomalies = []
        for i in range(len(msgs) - 1):
            m1 = msgs[i]
            m2 = msgs[i+1]
            
            if m1.sender_type == 'user' and m2.sender_type == 'assistant' and m1.session_id == m2.session_id:
                q_lower = m1.content.lower()
                is_greeting = any(re.search(rf"\b{w}\b", q_lower) for w in ['chào', 'hello', 'hi', 'hey', 'cám ơn', 'cảm ơn', 'alo'])
                
                meta = m2.meta_data or {}
                has_listings = "context_listings" in meta or meta.get("intent") in ["search", "price_check"]
                
                if is_greeting and has_listings:
                    anomalies.append(f"ANOMALY in Session {m1.session_id}:\n  User: '{m1.content}'\n  Assistant: '{m2.content[:150]}...'\n  Assistant Meta: {meta}\n" + "-"*50 + "\n")
                    
        with open('scratch/anomalies.txt', 'w', encoding='utf-8') as out_f:
            out_f.writelines(anomalies)
        print(f"Done. Found {len(anomalies)} anomalies. Saved to scratch/anomalies.txt")

if __name__ == "__main__":
    find_anomalies()
