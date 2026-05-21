import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from qdrant_client import QdrantClient
from qdrant_client.http import models as q_models
from app.core.config import get_settings
from app.orchestrator.embedding import EmbeddingService

settings = get_settings()
client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
embed_service = EmbeddingService.get_instance()

try:
    collection_name = settings.qdrant_collection or "memories"
    scope_key = "session:18:client:1"
    query = "Vạn Hạnh Mall"
    
    # 1. Embed query
    query_vector = embed_service.encode_single(query)
    
    # 2. Search using query_points
    import time
    start_time = time.time()
    
    results = client.query_points(
        collection_name=collection_name,
        query=query_vector,
        query_filter=q_models.Filter(
            must=[
                q_models.FieldCondition(
                    key="user_id",
                    match=q_models.MatchValue(value=scope_key)
                )
            ]
        ),
        limit=5
    )
    
    duration = time.time() - start_time
    print(f"Search took {duration:.4f}s")
    print(f"Found {len(results.points)} results:")
    for res in results.points:
        print(f"- Score: {res.score}")
        print(f"  Data: {repr(res.payload.get('data'))}")
        
except Exception as e:
    print("Error:", e)
