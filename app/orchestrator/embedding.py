"""BGE-M3 embedding service for semantic search and similarity.

Uses BAAI/bge-m3 from HuggingFace via sentence-transformers.
Singleton pattern ensures the model is loaded once and reused.
"""
from __future__ import annotations

import logging
from threading import Lock
from typing import ClassVar

from sentence_transformers import SentenceTransformer

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Singleton wrapper around BGE-M3 for generating text embeddings.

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
        model_name = get_settings().embedding_model
        logger.info("Loading embedding model: %s", model_name)
        self._model = SentenceTransformer(model_name)
        logger.info("Embedding model loaded. Dimension: %d", self.dimension)

    @property
    def dimension(self) -> int:
        return self._model.get_sentence_embedding_dimension()

    def encode(self, texts: list[str], batch_size: int = 32, normalize: bool = True) -> list[list[float]]:
        """Encode a list of texts into embedding vectors.

        Args:
            texts: List of strings to encode.
            batch_size: Batch size for encoding.
            normalize: Whether to L2-normalize the embeddings (recommended for cosine similarity).

        Returns:
            List of embedding vectors, each a list of floats.
        """
        if not texts:
            return []
        embeddings = self._model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=normalize,
            show_progress_bar=False,
        )
        return embeddings.tolist()

    def encode_single(self, text: str, normalize: bool = True) -> list[float]:
        """Encode a single text into an embedding vector."""
        return self.encode([text], normalize=normalize)[0]

    def similarity(self, text_a: str, text_b: str) -> float:
        """Compute cosine similarity between two texts."""
        vecs = self.encode([text_a, text_b], normalize=True)
        return sum(a * b for a, b in zip(vecs[0], vecs[1]))
