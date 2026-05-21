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

settings = get_settings()
client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

try:
    collection_name = settings.qdrant_collection or "memories"
    info = client.get_collection(collection_name)
    print("Collection:", collection_name)
    print("Payload schema:")
    for field_name, field_schema in info.payload_schema.items():
        print(f"  - {field_name}: {field_schema}")
except Exception as e:
    print("Error:", e)
