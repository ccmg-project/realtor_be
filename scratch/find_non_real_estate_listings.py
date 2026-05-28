import sys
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
                content = m1.content.lower()
                
                # List of keywords indicating real estate intent
                re_keywords = ['nhà', 'căn', 'chung cư', 'đất', 'tỷ', 'm2', 'phòng', 'thuê', 'bán', 'mua', 'biệt thự', 'phân khúc', 'giá', 'diện tích', 'khu vực', 'quận', 'phường', 'đường', 'hà đô', 'centrosa', 'mall', 'bình tân', 'thủ đức']
                has_re_keywords = any(kw in content for kw in re_keywords)
                
                meta = m2.meta_data or {}
                has_listings = "context_listings" in meta and len(meta.get("context_listings", [])) > 0
                
                if not has_re_keywords and has_listings:
                    anomalies.append(f"ANOMALY in Session {m1.session_id}:\n  User: '{m1.content}'\n  Assistant: '{m2.content[:150]}...'\n  Assistant Meta steps: {[s.get('step') for s in meta.get('steps', [])]}\n" + "-"*50 + "\n")
                    
        with open('scratch/non_re_anomalies.txt', 'w', encoding='utf-8') as out_f:
            out_f.writelines(anomalies)
        print(f"Done. Found {len(anomalies)} anomalies. Saved to scratch/non_re_anomalies.txt")

if __name__ == "__main__":
    find_anomalies()
