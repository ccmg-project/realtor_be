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
print("Qdrant URL:", settings.qdrant_url)

client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

try:
    collections = client.get_collections()
    print("Collections:")
    for col in collections.collections:
        name = col.name
        details = client.get_collection(name)
        print(f"- {name}: config={details.config}")
except Exception as e:
    print("Error querying Qdrant:", e)
