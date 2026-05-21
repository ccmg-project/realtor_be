import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from qdrant_client import QdrantClient
settings = get_settings() if 'get_settings' in globals() else None
from app.core.config import get_settings
settings = get_settings()

client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
print("QdrantClient class:", type(client))
print("Available methods on client:")
import inspect
for name, val in inspect.getmembers(client, predicate=inspect.ismethod):
    print(f"- {name}")
