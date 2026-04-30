import os

from mem0 import Memory


class Mem0Service:
    def __init__(self) -> None:
        self.memory = Memory.from_config(
            {
                "vector_store": {
                    "provider": "qdrant",
                    "config": {
                        "url": os.getenv("QDRANT_URL", "http://localhost:6333"),
                        "api_key": os.getenv("QDRANT_API_KEY"),
                        "collection_name": os.getenv("QDRANT_COLLECTION", "memories"),
                        "embedding_model_dims": 1024,
                    },
                },
                "llm": {
                    "provider": "gemini",
                    "config": {
                        "api_key": os.getenv("GOOGLE_API_KEY", ""),
                        "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite"),
                    },
                },
                "embedder": {
                    "provider": "huggingface",
                    "config": {
                        "model": os.getenv("HF_EMBEDDING_MODEL", "BAAI/bge-m3"),
                        "embedding_dims": 1024,
                    },
                },
            }
        )

    def search(self, query: str, user_id: str):
        return self.memory.search(query, filters={"user_id": user_id})

    def add(self, messages, user_id: str):
        return self.memory.add(messages, user_id=user_id)
