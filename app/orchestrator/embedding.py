"""Gemini-based embedding service for semantic search and similarity.

Uses google-genai library to call Gemini's embedding model.
Singleton pattern ensures the client is loaded once and reused.
"""
from __future__ import annotations

import logging
from threading import Lock
from typing import ClassVar

from google import genai
from google.genai import types

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Singleton wrapper around Gemini for generating text embeddings.

    Usage::

        service = EmbeddingService.get_instance()
        vectors = service.encode(["Tìm nhà 3 tỷ ở Thủ Đức"])
    """

    _instance: ClassVar[EmbeddingService | None] = None
    _lock: ClassVar[Lock] = Lock()

    def __init__(self) -> None:
        raise RuntimeError("Use EmbeddingService.get_instance() instead")

    @classmethod
    def get_instance(cls) -> EmbeddingService:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    obj = object.__new__(cls)
                    obj._init_model()
                    cls._instance = obj
        return cls._instance

    def _init_model(self) -> None:
        settings = get_settings()
        self.model_name = settings.embedding_model
        logger.info("Initializing Gemini embedding client for model: %s", self.model_name)
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self._dimension = 768
        logger.info("Embedding client initialized. Dimension: %d", self.dimension)

    @property
    def dimension(self) -> int:
        return self._dimension

    def encode(self, texts: list[str], batch_size: int = 32, normalize: bool = True) -> list[list[float]]:
        """Encode a list of texts into embedding vectors.

        Args:
            texts: List of strings to encode.
            batch_size: Batch size for encoding.
            normalize: Whether to L2-normalize the embeddings.

        Returns:
            List of embedding vectors, each a list of floats.
        """
        if not texts:
            return []
        
        results = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            batch = [text.replace("\n", " ") for text in batch]
            
            try:
                response = self.client.models.embed_content(
                    model=self.model_name,
                    contents=batch,
                    config=types.EmbedContentConfig(output_dimensionality=self._dimension)
                )
                for emb in response.embeddings:
                    results.append(emb.values)
            except Exception as e:
                logger.error("Failed to generate embedding for batch: %s", e)
                for _ in batch:
                    results.append([0.0] * self._dimension)
                    
        return results

    def encode_single(self, text: str, normalize: bool = True) -> list[float]:
        """Encode a single text into an embedding vector."""
        return self.encode([text], normalize=normalize)[0]

    def similarity(self, text_a: str, text_b: str) -> float:
        """Compute cosine similarity between two texts."""
        vecs = self.encode([text_a, text_b], normalize=True)
        if len(vecs) < 2:
            logger.warning("similarity() received fewer than 2 vectors from encode(); returning 0.0")
            return 0.0
        return sum(a * b for a, b in zip(vecs[0], vecs[1]))
