import os
from dataclasses import dataclass
from uuid import uuid4

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, Filter, FieldCondition, MatchValue, VectorParams, models


COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "memories")


@dataclass
class MemoryItem:
    text: str
    source: str


class MemoryStore:
    def __init__(self) -> None:
        self.client = QdrantClient(
            url=os.getenv("QDRANT_URL", "http://localhost:6333"),
            api_key=os.getenv("QDRANT_API_KEY"),
        )
        self.embeddings = GoogleGenerativeAIEmbeddings(model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-2"))

    def ensure_collection(self) -> None:
        if self.client.collection_exists(COLLECTION_NAME):
            return

        self.client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
        )

    def add_memory(self, user_id: int, text: str, source: str = "chat") -> None:
        vector = self.embeddings.embed_query(text)
        self.client.upsert(
            collection_name=COLLECTION_NAME,
            points=[
                models.PointStruct(
                    id=uuid4().hex,
                    vector=vector,
                    payload={"user_id": user_id, "text": text, "source": source},
                )
            ],
        )

    def search(self, user_id: int, query: str, limit: int = 3) -> list[MemoryItem]:
        vector = self.embeddings.embed_query(query)
        result = self.client.query_points(
            collection_name=COLLECTION_NAME,
            query=vector,
            limit=limit,
            with_payload=True,
            query_filter=Filter(must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]),
        )
        items: list[MemoryItem] = []
        for point in result.points:
            payload = point.payload or {}
            items.append(MemoryItem(text=str(payload.get("text", "")), source=str(payload.get("source", "chat"))))
        return items
