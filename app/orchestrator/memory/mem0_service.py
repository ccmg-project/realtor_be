"""Mem0 Service — long-term memory management via Mem0 + Qdrant.

Key design decisions:
- ContextVar-based UUID patching (async-safe, no global race conditions)
- Direct Qdrant vector search (bypasses Mem0's NLP overhead)
- Short domain-specific extraction prompt (vs Mem0 default ~7000 tokens)
- score_threshold on retrieval to avoid low-quality memories
- infer=False: we control extraction, Mem0 only handles storage
"""
from __future__ import annotations

import contextvars
import logging
import sys
import uuid
import uuid as _uuid_module
from contextlib import contextmanager
from typing import Any

import mem0.configs.prompts as _mem0_prompts
import mem0.memory.main as _mem0_main
from mem0 import Memory
from qdrant_client import QdrantClient
from qdrant_client.http import models as q_models
from qdrant_client.http.models import PayloadSchemaType

from app.core.config import get_settings
from app.orchestrator.embedding import EmbeddingService

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_NAMESPACE = uuid.UUID("1089698e-6064-49ef-9c4c-0d45515fea7b")
_ORIGINAL_UUID4 = _uuid_module.uuid4
_INDEXED_FIELDS = ("session_id", "client_id", "user_id", "broker_user_id")
_MEM0_CREATE_FUNCS = frozenset({
    "_add_to_vector_store", "_create_memory", "_create_procedural_memory", "add", "add_memory",
})

# Minimum similarity score for retrieved memories (0-1).
# Keeps only high-confidence matches; lower = more recall, higher = more precision.
_SEARCH_SCORE_THRESHOLD = 0.72
_SEARCH_LIMIT = 10

# Mem0's default ADDITIVE_EXTRACTION_PROMPT is ~7000 tokens.
# No public API to override it → patch both modules (the source module and the
# importer, since Python caches the reference at import time in each module).
_CRM_EXTRACTION_PROMPT = """\
Extract broker-relevant client memory from this conversation.

Store ONLY:
- Client name / contact info
- Client preferences: budget, district, property type, room count
- Criteria changes (e.g. "Client reduced budget from 5B to 4B", \
"dropped parking requirement", "added Quận 7 to preferred areas")
- Properties recommended: street + district + price (brief)
- Client feedback on shown properties

For contradictions/updates: capture the CHANGE as one memory \
(e.g. "Client switched from apartment to house preference") and \
link to the old memory via linked_memory_ids — do NOT create two \
conflicting standalone memories.

Ignore: greetings, generic property descriptions, AI explanations, \
comparison tables, info already in Existing Memories with no new context.

Return strict JSON (all entries are implicitly ADD):
{"memory": [{"id": "0", "text": "...", "linked_memory_ids": ["uuid-if-related"]}]}
If nothing memorable: {"memory": []}
"""


# ---------------------------------------------------------------------------
# Async-safe deterministic UUID patching
# ---------------------------------------------------------------------------

# One ContextVar per coroutine/task — no race conditions with concurrent requests.
_UUID_FACTORY: contextvars.ContextVar[Any] = contextvars.ContextVar("_mem0_uuid_factory", default=None)


def _patched_uuid4() -> uuid.UUID:
    """Global uuid4 replacement — delegates to per-task factory when active."""
    factory = _UUID_FACTORY.get()
    if factory is None:
        return _ORIGINAL_UUID4()
    return factory()


# Install ONCE at module import time (not per-request)
_uuid_module.uuid4 = _patched_uuid4


@contextmanager
def deterministic_uuid_context(session_id: int, client_id: int | None, broker_user_id: int | None):
    """Set a per-coroutine deterministic UUID factory for the duration of a Mem0 add() call.

    Uses ContextVar instead of a global replace so concurrent async workers
    each get their own factory — no race conditions.
    """
    client_part = str(client_id) if client_id is not None else "none"
    broker_part = str(broker_user_id) if broker_user_id is not None else "none"

    def make_id() -> uuid.UUID:
        """Inspect the Mem0 call stack to find the memory text, then UUID5 it."""
        import inspect
        stack = inspect.stack()
        in_mem0_create = False

        for frame_info in stack:
            fname = frame_info.filename
            if "storage.py" in fname or "sqlite" in fname:
                break
            if "mem0" in fname and "main.py" in fname and frame_info.function in _MEM0_CREATE_FUNCS:
                in_mem0_create = True
                break

        if not in_mem0_create:
            return _ORIGINAL_UUID4()

        # Walk up the stack to find the memory text being stored
        frame = sys._getframe(1)
        text: str | None = None
        while frame:
            loc = frame.f_locals
            if "data" in loc and isinstance(loc["data"], str):
                text = loc["data"]
                break
            if "text" in loc and isinstance(loc["text"], str):
                text = loc["text"]
                break
            frame = frame.f_back

        if text:
            name = f"session:{session_id}:client:{client_part}:broker:{broker_part}:text:{text}"
            return uuid.uuid5(_NAMESPACE, name)
        return _ORIGINAL_UUID4()

    token = _UUID_FACTORY.set(make_id)
    try:
        yield
    finally:
        _UUID_FACTORY.reset(token)


# ---------------------------------------------------------------------------
# Mem0Service
# ---------------------------------------------------------------------------

class Mem0Service:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    @staticmethod
    def build_scope_key(session_id: int, client_id: int | None) -> str:
        """Build a stable scope string used as Mem0 user_id for a session/client pair."""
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

        self.memory = Memory.from_config({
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
                "config": {"api_key": api_key, "model": settings.mem0_llm_model},
            },
            "embedder": {
                "provider": "gemini",
                "config": {"api_key": api_key, "model": settings.embedding_model},
            },
        })

        # Override the default ~7000-token extraction prompt in both:
        #  - mem0.configs.prompts  (source definition)
        #  - mem0.memory.main      (imported reference used at call time)
        _mem0_prompts.ADDITIVE_EXTRACTION_PROMPT = _CRM_EXTRACTION_PROMPT
        _mem0_main.ADDITIVE_EXTRACTION_PROMPT = _CRM_EXTRACTION_PROMPT

        self.collection_name = collection_name
        self.q_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
        self._create_qdrant_indices()
        self._initialized = True

    def _create_qdrant_indices(self) -> None:
        """Create keyword payload indices for the fields we filter on."""
        try:
            for field in _INDEXED_FIELDS:
                try:
                    self.q_client.create_payload_index(
                        collection_name=self.collection_name,
                        field_name=field,
                        field_schema=PayloadSchemaType.KEYWORD,
                    )
                    logger.debug("Qdrant payload index ready: %s", field)
                except Exception as err:
                    logger.debug("Qdrant index check for %s: %s", field, err)
        except Exception as err:
            logger.warning("Failed to create Qdrant indices: %s", err)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def search(self, query: str, scope_key: str) -> list[str]:
        """Return relevant memory texts for *query* within the given scope.

        Queries Qdrant directly to avoid Mem0's NLP/reranking overhead.
        Uses score_threshold to filter low-quality matches.
        Falls back to the mem0 library on failure.
        """
        try:
            query_vector = EmbeddingService.get_instance().encode_single(query)
            results = self.q_client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=q_models.Filter(
                    must=[q_models.FieldCondition(
                        key="user_id",
                        match=q_models.MatchValue(value=scope_key),
                    )]
                ),
                score_threshold=_SEARCH_SCORE_THRESHOLD,
                limit=_SEARCH_LIMIT,
            )
            texts = [
                str(p.payload.get("data") or p.payload.get("text") or p.payload.get("content", ""))
                for p in results.points
                if p.payload
            ]
            return [t for t in texts if t]

        except Exception as exc:
            logger.warning("Direct Qdrant search failed for %s: %s — falling back to mem0", scope_key, exc)
            return self._search_via_mem0(query, scope_key)

    def _search_via_mem0(self, query: str, scope_key: str) -> list[str]:
        try:
            raw = self.memory.search(query, filters={"user_id": scope_key})
            items = raw.get("results", []) if isinstance(raw, dict) else raw
            texts = [
                str(item.get("memory") or item.get("text") or item.get("content") or "")
                if isinstance(item, dict) else str(item)
                for item in items
            ]
            return [t for t in texts if t]
        except Exception as exc:
            logger.error("Mem0 fallback search also failed: %s", exc)
            return []

    def add(
        self,
        content: str | list[dict],
        session_id: int,
        client_id: int | None,
        broker_user_id: int | None,
        infer: bool = False,
        memory_type: str = "client_memory",
    ) -> Any:
        """Add memories scoped to session/client, using deterministic IDs.

        Args:
            content:       Raw text or pre-formatted message list.
            session_id:    Current chat session ID.
            client_id:     Client being discussed (None if no client context).
            broker_user_id: Broker who owns the session.
            infer:         Let Mem0 extract facts automatically (default: False —
                           caller controls extraction for cost/stability).
            memory_type:   Category tag stored in metadata for future filtering
                           (e.g. "client_memory", "client_preference", "property_rec").
        """
        scope_key = self.build_scope_key(session_id, client_id)
        metadata = {
            "session_id":    str(session_id),
            "client_id":     str(client_id) if client_id is not None else "none",
            "broker_user_id": str(broker_user_id) if broker_user_id is not None else "none",
            "memory_type":   memory_type,
        }
        try:
            with deterministic_uuid_context(session_id, client_id, broker_user_id):
                return self.memory.add(content, user_id=scope_key, metadata=metadata, infer=infer)
        except Exception as exc:
            logger.warning("Mem0 add failed for scope %s: %s", scope_key, exc)
            return None

    def get_all(self, session_id: int, client_id: int | None) -> list[dict]:
        """Return all stored memories for a session/client scope."""
        scope_key = self.build_scope_key(session_id, client_id)
        try:
            res = self.memory.get_all(filters={"user_id": scope_key})
            return res.get("results", []) if isinstance(res, dict) else (res or [])
        except Exception as exc:
            logger.warning("Mem0 get_all failed for scope %s: %s", scope_key, exc)
            return []

    def delete_memory(self, memory_id: str) -> bool:
        """Delete a single memory by ID. Returns True on success."""
        try:
            self.memory.delete(memory_id)
            return True
        except Exception as exc:
            logger.warning("Mem0 delete failed for %s: %s", memory_id, exc)
            return False
