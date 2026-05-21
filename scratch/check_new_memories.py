import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from qdrant_client import QdrantClient
from app.core.config import get_settings
from qdrant_client.http import models as q_models

settings = get_settings()
client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

try:
    collection_name = settings.qdrant_collection or "memories"
    
    # Let's search for points that have session_id = "23"
    res = client.scroll(
        collection_name=collection_name,
        scroll_filter=q_models.Filter(
            must=[
                q_models.FieldCondition(
                    key="session_id",
                    match=q_models.MatchValue(value="23")
                )
            ]
        ),
        limit=10,
        with_payload=True,
        with_vectors=False
    )
    
    print("Memories with session_id = 23:")
    for point in res[0]:
        print(f"ID: {point.id}")
        print(f"Payload: {point.payload}")
        print("-" * 40)
        
    # Also scroll points that have a broker_user_id != "none"
    res_broker = client.scroll(
        collection_name=collection_name,
        scroll_filter=q_models.Filter(
            must_not=[
                q_models.FieldCondition(
                    key="broker_user_id",
                    match=q_models.MatchValue(value="none")
                )
            ]
        ),
        limit=10,
        with_payload=True,
        with_vectors=False
    )
    print("\nMemories with broker_user_id != 'none':")
    for point in res_broker[0]:
        print(f"ID: {point.id}")
        print(f"Payload: {point.payload}")
        print("-" * 40)

except Exception as e:
    print("Error:", e)
