"""Mem0 Service wrapper for long-term memory management using Qdrant vector database."""
from __future__ import annotations

import logging
import uuid
import sys
from contextlib import contextmanager
from typing import Any

from app.core.config import get_settings
from mem0 import Memory

logger = logging.getLogger(__name__)

# Base UUID namespace for generating deterministic memory IDs (UUID v5)
NAMESPACE_MEM0 = uuid.UUID("1089698e-6064-49ef-9c4c-0d45515fea7b")


@contextmanager
def deterministic_uuid_context(session_id: int, client_id: int | None, broker_user_id: int | None):
    """Context manager to temporarily override uuid.uuid4 with uuid.uuid5 for deterministic memory IDs."""
    original_uuid4 = uuid.uuid4

    def patched_uuid4():
        import inspect
        stack = inspect.stack()
        is_mem0_memory_creation = False

        for frame_info in stack:
            filename = frame_info.filename
            if "storage.py" in filename or "sqlite" in filename:
                is_mem0_memory_creation = False
                break
            if "mem0" in filename and "main.py" in filename:
                if frame_info.function in ("_add_to_vector_store", "_create_memory", "_create_procedural_memory", "add", "add_memory"):
                    is_mem0_memory_creation = True

        if is_mem0_memory_creation:
            # Inspect local variables up the stack to find the memory text/data being processed
            frame = sys._getframe(1)
            text = None
            while frame:
                locals_dict = frame.f_locals
                if "data" in locals_dict and isinstance(locals_dict["data"], str):
                    text = locals_dict["data"]
                    break
                if "text" in locals_dict and isinstance(locals_dict["text"], str):
                    text = locals_dict["text"]
                    break
                frame = frame.f_back

            if text:
                client_part = str(client_id) if client_id is not None else "none"
                broker_part = str(broker_user_id) if broker_user_id is not None else "none"
                name = f"session:{session_id}:client:{client_part}:broker:{broker_part}:text:{text}"
                return uuid.uuid5(NAMESPACE_MEM0, name)

        return original_uuid4()

    uuid.uuid4 = patched_uuid4
    try:
        yield
    finally:
        uuid.uuid4 = original_uuid4


class Mem0Service:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    @staticmethod
    def build_scope_key(session_id: int, client_id: int | None) -> str:
        """Build a stable long-term memory scope for a session/client pair."""
        client_part = str(client_id) if client_id is not None else "none"
        return f"session:{session_id}:client:{client_part}"

    def __init__(self) -> None:
        if self._initialized:
            return
        settings = get_settings()

        api_key = settings.gemini_api_key
        qdrant_url = settings.qdrant_url or "http://localhost:6333"
        qdrant_api_key = settings.qdrant_api_key or None
        collection_name = settings.qdrant_collection or "memories"
        embedding_model = settings.embedding_model

        config = {
            "vector_store": {
                "provider": "qdrant",
                "config": {
                    "url": qdrant_url,
                    "api_key": qdrant_api_key,
                    "collection_name": collection_name,
                    "embedding_model_dims": 768,
                },
            },
            "llm": {
                "provider": "gemini",
                "config": {
                    "api_key": api_key,
                    "model": settings.llm_model or "gemini-2.5-flash-lite",
                },
            },
            "embedder": {
                "provider": "gemini",
                "config": {
                    "api_key": api_key,
                    "model": embedding_model,
                },
            },
        }

        self.memory = Memory.from_config(config)
        self._initialized = True

        # Keep client reference for fast direct querying
        from qdrant_client import QdrantClient
        self.collection_name = collection_name
        self.q_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)

        # Initialize Qdrant payload index for custom metadata fields to optimize querying
        try:
            from qdrant_client.http.models import PayloadSchemaType
            for field in ["session_id", "client_id", "user_id", "broker_user_id"]:
                try:
                    self.q_client.create_payload_index(
                        collection_name=collection_name,
                        field_name=field,
                        field_schema=PayloadSchemaType.KEYWORD,
                    )
                    logger.info("Successfully created payload index on %s in Qdrant", field)
                except Exception as index_err:
                    # Ignore if the index already exists or fail silently with debug log
                    logger.debug("Qdrant index create check for %s: %s", field, index_err)
        except Exception as q_err:
            logger.warning("Failed to connect to Qdrant to create indices: %s", q_err)

    def search(self, query: str, scope_key: str) -> list[str]:
        """Search relevant memories within a session/client scope directly from Qdrant to bypass spaCy NLP overhead."""
        try:
            from qdrant_client.http import models as q_models
            from app.orchestrator.embedding import EmbeddingService
            
            # 1. Generate query embedding using Gemini EmbeddingService
            embed_service = EmbeddingService.get_instance()
            query_vector = embed_service.encode_single(query)
            
            # 2. Query Qdrant memories directly
            results = self.q_client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=q_models.Filter(
                    must=[
                        q_models.FieldCondition(
                            key="user_id",
                            match=q_models.MatchValue(value=scope_key)
                        )
                    ]
                ),
                limit=10
            )
            
            memory_texts: list[str] = []
            for res in results.points:
                payload = res.payload or {}
                text = payload.get("data") or payload.get("text") or payload.get("content")
                if text:
                    memory_texts.append(str(text))
            return [x for x in memory_texts if x]
            
        except Exception as exc:
            logger.warning("Direct memories search failed for scope %s: %s. Falling back to mem0 library search.", scope_key, exc)
            try:
                memories = self.memory.search(query, filters={"user_id": scope_key})
                memory_texts = []
                results = memories.get("results", []) if isinstance(memories, dict) else memories
                for item in results:
                    if isinstance(item, dict):
                        memory_texts.append(str(item.get("memory") or item.get("text") or item.get("content") or ""))
                    else:
                        memory_texts.append(str(item))
                return [x for x in memory_texts if x]
            except Exception as fallback_exc:
                logger.error("Fallback Mem0 search also failed: %s", fallback_exc)
                return []

    def add(
        self,
        content: str | list[dict],
        session_id: int,
        client_id: int | None,
        broker_user_id: int | None,
        infer: bool = False,
    ) -> Any:
        """Add memories within a session/client scope using deterministic IDs and structured metadata."""
        scope_key = self.build_scope_key(session_id, client_id)

        metadata = {
            "session_id": str(session_id),
            "client_id": str(client_id) if client_id is not None else "none",
            "broker_user_id": str(broker_user_id) if broker_user_id is not None else "none",
        }

        try:
            with deterministic_uuid_context(session_id, client_id, broker_user_id):
                return self.memory.add(content, user_id=scope_key, metadata=metadata, infer=infer)
        except Exception as exc:
            logger.warning("Mem0 add failed for scope %s: %s", scope_key, exc)
            return None

    def refresh_scope(self, scope_key: str) -> None:
        """Best-effort hook for a changed session/client memory scope."""
        logger.info("Mem0 scope refreshed: %s", scope_key)

    def get_all(self, session_id: int, client_id: int | None) -> list[dict]:
        """Get all memories within a session/client scope."""
        scope_key = self.build_scope_key(session_id, client_id)
        try:
            res = self.memory.get_all(filters={"user_id": scope_key})
            if isinstance(res, dict) and "results" in res:
                return res["results"]
            return res or []
        except Exception as exc:
            logger.warning("Mem0 get_all failed for scope %s: %s", scope_key, exc)
            return []

    def delete_memory(self, memory_id: str) -> bool:
        """Delete a specific memory by ID."""
        try:
            self.memory.delete(memory_id)
            return True
        except Exception as exc:
            logger.warning("Mem0 delete failed for memory %s: %s", memory_id, exc)
            return False
