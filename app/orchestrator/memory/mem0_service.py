"""Mem0 Service wrapper for long-term memory management using Qdrant vector database."""
from __future__ import annotations

import os
from typing import Any
from mem0 import Memory
from app.core.config import get_settings


class Mem0Service:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        settings = get_settings()

        # Use gemini_api_key from settings directly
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

    def search(self, query: str, user_id: str) -> list[str]:
        """Search relevant memories for a user and return list of strings."""
        try:
            memories = self.memory.search(query, filters={"user_id": user_id})
            memory_texts = []
            results = memories.get("results", []) if isinstance(memories, dict) else memories
            for item in results:
                if isinstance(item, dict):
                    memory_texts.append(str(item.get("memory") or item.get("text") or item.get("content") or ""))
                else:
                    memory_texts.append(str(item))
            return [x for x in memory_texts if x]
        except Exception as e:
            # Safe fallback if search fails
            print(f"Error searching memories: {e}")
            return []

    def add(self, content: str | list[dict], user_id: str, infer: bool = False) -> Any:
        """Add memories for a user."""
        try:
            return self.memory.add(content, user_id=user_id, infer=infer)
        except Exception as e:
            print(f"Error adding memories: {e}")
            return None
