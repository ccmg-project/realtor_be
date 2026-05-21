import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import json

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from qdrant_client import QdrantClient
from app.core.config import get_settings

settings = get_settings()
client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

try:
    collection_name = settings.qdrant_collection or "memories"
    res = client.scroll(
        collection_name=collection_name,
        limit=5,
        with_payload=True,
        with_vectors=False
    )
    
    out = []
    for point in res[0]:
        out.append({
            "id": str(point.id),
            "payload": point.payload
        })
        
    with open("scratch/memories_payload.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("Saved to scratch/memories_payload.json")
except Exception as e:
    print("Error:", e)
