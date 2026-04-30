import os
from datetime import datetime
from typing import Optional
from uuid import uuid4

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, Filter, VectorParams, models

from generate_embeddings import generate_embeddings


client = AsyncQdrantClient(
    url=os.getenv("QDRANT_URL", "http://localhost:6333"),
    api_key=os.getenv("QDRANT_API_KEY"),
)
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "memories")


class EmbeddedMemory:
    def __init__(self, user_id: int, memory_text: str, categories: list[str], date: str, embedding: list[float]):
        self.user_id = user_id
        self.memory_text = memory_text
        self.categories = categories
        self.date = date
        self.embedding = embedding


class RetrievedMemory:
    def __init__(self, point_id: str, user_id: int, memory_text: str, categories: list[str], date: str, score: float):
        self.point_id = point_id
        self.user_id = user_id
        self.memory_text = memory_text
        self.categories = categories
        self.date = date
        self.score = score


async def create_memory_collection():
    if not (await client.collection_exists(COLLECTION_NAME)):
        await client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
        )
        await client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="user_id",
            field_schema=models.PayloadSchemaType.INTEGER,
        )
        await client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="categories",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )


async def insert_memories(memories: list[EmbeddedMemory]):
    await client.upsert(
        collection_name=COLLECTION_NAME,
        points=[
            models.PointStruct(
                id=uuid4().hex,
                payload={
                    "user_id": memory.user_id,
                    "categories": memory.categories,
                    "memory_text": memory.memory_text,
                    "date": memory.date,
                },
                vector=memory.embedding,
            )
            for memory in memories
        ],
    )


async def search_memories(search_vector: list[float], user_id: int, categories: Optional[list[str]] = None):
    must_conditions: list[models.Condition] = [models.FieldCondition(key="user_id", match=models.MatchValue(value=user_id))]
    if categories:
        must_conditions.append(models.FieldCondition(key="categories", match=models.MatchAny(any=categories)))

    outs = await client.query_points(
        collection_name=COLLECTION_NAME,
        query=search_vector,
        with_payload=True,
        query_filter=Filter(must=must_conditions),
        score_threshold=0.1,
        limit=2,
    )

    return [convert_retrieved_records(point) for point in outs.points if point is not None]


async def delete_records(point_ids):
    await client.delete(collection_name=COLLECTION_NAME, points_selector=models.PointIdsList(points=point_ids))


async def fetch_all_user_records(user_id):
    out = await client.query_points(
        collection_name=COLLECTION_NAME,
        query_filter=Filter(must=[models.FieldCondition(key="user_id", match=models.MatchValue(value=user_id))]),
    )
    return [convert_retrieved_records(point) for point in out.points]


def convert_retrieved_records(point) -> RetrievedMemory:
    return RetrievedMemory(
        point_id=point.id,
        user_id=point.payload["user_id"],
        memory_text=point.payload["memory_text"],
        categories=point.payload["categories"],
        date=point.payload["date"],
        score=point.score,
    )


async def get_all_categories(user_id):
    facet_filter = Filter(must=[models.FieldCondition(key="user_id", match=models.MatchValue(value=user_id))])
    facet_result = await client.facet(collection_name=COLLECTION_NAME, key="categories", facet_filter=facet_filter, limit=1000)
    return [hit.value for hit in facet_result.hits]


async def upsert_memory_from_messages(user_id: int, messages: list[dict]):
    text = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
    embedding = (await generate_embeddings([text]))[0]
    await insert_memories(
        [
            EmbeddedMemory(
                user_id=user_id,
                memory_text=text,
                categories=["chat"],
                date=datetime.now().strftime("%Y-%m-%d %H:%M"),
                embedding=embedding,
            )
        ]
    )
