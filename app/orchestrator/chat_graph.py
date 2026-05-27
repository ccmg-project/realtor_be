"""LangGraph workflow for chat orchestration with intent-based conditional routing."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from langgraph.graph import END, StateGraph

from app.core.config import get_settings
from app.core.logger import logger
from app.orchestrator.chat_state import ChatOrchestrationState
from app.orchestrator.memory.mem0_service import Mem0Service
from app.orchestrator.memory_summary import (
    build_memory_scope_key,
    get_memory_context,
    is_large_context_shift,
    truncate_text,
)
from app.orchestrator.nodes.context_assembler import (
    assemble_client_context,
    assemble_full_context,
    assemble_search_context,
)
from app.orchestrator.nodes.intent_classifier import classify_intent
from app.orchestrator.nodes.session_loader import load_session_state
from app.orchestrator.prompt_manager import PromptManager


# ────────────────────────────────────────────────────
# Format helpers
# ────────────────────────────────────────────────────

def _format_history(history: list[dict[str, Any]]) -> str:
    if not history:
        return "Không có lịch sử trò chuyện trước đó."
    lines = []
    for item in history:
        role = 'Broker' if item['sender_type'] == 'user' else 'AI Copilot'
        content = item['content']
        content = truncate_text(content)
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def _format_client(client: dict[str, Any]) -> str:
    if not client:
        return "Chưa gắn thông tin khách hàng."
    return (
        f"- Tên khách hàng: {client.get('name', 'N/A')}\n"
        f"- SĐT: {client.get('phone', 'N/A')}\n"
        f"- Ngân sách: {client.get('budget', 'N/A')} VNĐ\n"
        f"- Khu vực quan tâm: {client.get('preferred_location', 'N/A')}\n"
        f"- Yêu cầu chi tiết: {client.get('notes', 'N/A')}"
    )


def _format_search(search: dict[str, Any]) -> str:
    if not search or not search.get("items"):
        return "Không tìm thấy bất động sản nào phù hợp."
    lines = []
    for i, item in enumerate(search["items"], 1):
        lines.append(
            f"{i}. {item.get('title')} - Giá: {item.get('price')} VNĐ - DT: {item.get('area')} m²\n"
            f"   Địa chỉ: {item.get('address')}\n"
            f"   Mô tả: {item.get('description', '')[:100]}..."
        )
    return "\n".join(lines)


# ────────────────────────────────────────────────────
# Intent → prompt key mapping
# ────────────────────────────────────────────────────

_INTENT_PROMPT_MAP = {
    "greeting": "chat_greeting",
    "search": "chat_search",
    "consult": "chat_consult",
    "client_info": "chat_client_info",
    "price_check": "chat_price_check",
}


def build_chat_graph(session_fetcher, client_context_fetcher, search_fetcher, llm, checkpointer=None):
    """Build the LangGraph workflow with intent-based conditional routing."""
    prompt_manager = PromptManager()
    mem0_service = Mem0Service()

    # ── Node functions ──────────────────────────────

    def load_session_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[load_session_node] Starting session loading...")
        load_session_state(session_fetcher, state)
        state.message_text = state.message_text.strip()

        session = session_fetcher.get_session_by_scope(
            tenant_id=state.tenant_id,
            broker_user_id=state.broker_user_id,
            session_id=state.session_id,
        )
        session_context = get_memory_context(session)
        memory_scope_key = build_memory_scope_key(session)
        state.trace_meta.setdefault("memory_scope_key", memory_scope_key)
        state.trace_meta.setdefault("memory_context", session_context)

        if is_large_context_shift(session):
            mem0_service.refresh_scope(memory_scope_key)
            state.trace_meta["memory_refreshed"] = True
        else:
            state.trace_meta["memory_refreshed"] = False

        # Load memories from Mem0 using session/client scope
        t_mem_start = time.perf_counter()
        memories = mem0_service.search(state.message_text, scope_key=memory_scope_key)
        state.memories = memories
        logger.info(
            "[load_session_node] Mem0 search completed in %.3fs (found %d memories)",
            time.perf_counter() - t_mem_start,
            len(memories)
        )

        state.append_trace("session_loader.done", memories_count=len(memories), memory_scope_key=memory_scope_key)
        logger.info("[load_session_node] Completed in %.3fs", time.perf_counter() - t_start)
        return state

    def classify_intent_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[classify_intent_node] Starting intent classification for query: '%s'", state.message_text[:80])
        classify_intent(llm, prompt_manager, state)
        logger.info(
            "[classify_intent_node] Completed in %.3fs. Intent: '%s' (confidence: %.2f), Filters: %s",
            time.perf_counter() - t_start,
            state.intent,
            state.intent_confidence,
            state.extracted_filters
        )
        return state

    def assemble_search_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[assemble_search_node] Assembling search context...")
        assemble_search_context(client_context_fetcher, search_fetcher, state)
        state.append_trace("context_assembler.search_only")
        logger.info("[assemble_search_node] Completed in %.3fs", time.perf_counter() - t_start)
        return state

    def assemble_client_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[assemble_client_node] Assembling client context...")
        assemble_client_context(client_context_fetcher, search_fetcher, state)
        state.append_trace("context_assembler.client_only")
        logger.info("[assemble_client_node] Completed in %.3fs", time.perf_counter() - t_start)
        return state

    def assemble_full_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[assemble_full_node] Assembling full context (client + search)...")
        assemble_full_context(client_context_fetcher, search_fetcher, state)
        state.append_trace("context_assembler.full")
        logger.info("[assemble_full_node] Completed in %.3fs", time.perf_counter() - t_start)
        return state

    def llm_greeting_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        """Lightweight greeting — no context needed."""
        t_start = time.perf_counter()
        logger.info("[llm_greeting_node] Generating greeting response...")
        
        summary_val = state.session_context.get("summary_text")
        if isinstance(summary_val, dict):
            import json
            summary_str = json.dumps(summary_val, ensure_ascii=False, indent=2)
        else:
            summary_str = str(summary_val) if summary_val else "Không có tóm tắt hội thoại trước đó."

        context: dict[str, Any] = {
            "message": state.message_text,
            "history": _format_history(state.history),
            "summary": summary_str,
            "memories": "\n- ".join(state.memories) if state.memories else "Không có ký ức liên quan.",
        }
        messages = prompt_manager.render_messages("chat_greeting", context)
        if llm is not None:
            state.response_text = llm.invoke_messages(messages)
        else:
            state.response_text = "Xin chào! Tôi là AI Copilot hỗ trợ broker bất động sản."
        state.append_trace("llm.greeting", prompt_version="v1")
        logger.info(
            "[llm_greeting_node] Completed in %.3fs. Response snippet: '%s'",
            time.perf_counter() - t_start,
            (state.response_text or "")[:80].replace('\n', ' ')
        )
        return state

    def llm_with_context_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        """LLM node that uses the appropriate prompt based on intent."""
        t_start = time.perf_counter()
        prompt_key = _INTENT_PROMPT_MAP.get(state.intent, "chat_consult")
        logger.info("[llm_with_context_node] Generating response for intent '%s' (prompt: '%s')...", state.intent, prompt_key)

        summary_val = state.session_context.get("summary_text")
        if isinstance(summary_val, dict):
            import json
            summary_str = json.dumps(summary_val, ensure_ascii=False, indent=2)
        else:
            summary_str = str(summary_val) if summary_val else "Không có tóm tắt hội thoại trước đó."

        context: dict[str, Any] = {
            "message": state.message_text,
            "history": _format_history(state.history),
            "summary": summary_str,
            "memories": "\n- ".join(state.memories) or "Không có ký ức liên quan.",
        }
        if state.intent in ("consult", "client_info"):
            context["client"] = _format_client(state.client_context)
        if state.intent in ("consult", "search", "price_check"):
            context["search"] = _format_search(state.search_context)

        messages = prompt_manager.render_messages(prompt_key, context)
        if llm is not None:
            state.response_text = llm.invoke_messages(messages)
        else:
            state.response_text = "Đã nhận yêu cầu, nhưng chưa có LLM provider cấu hình."
        state.append_trace("llm.generate", intent=state.intent, prompt_key=prompt_key, prompt_version="v1")
        logger.info(
            "[llm_with_context_node] Completed in %.3fs. Response snippet: '%s'",
            time.perf_counter() - t_start,
            (state.response_text or "")[:80].replace('\n', ' ')
        )
        return state

    def build_trace_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[build_trace_node] Starting trace builder...")
        
        prompt_key = None
        prompt_version = None
        for step_info in state.trace_meta.get("steps", []):
            if step_info.get("step") in ("llm.generate", "llm.greeting"):
                prompt_key = step_info.get("prompt_key", "chat_greeting")
                prompt_version = step_info.get("prompt_version")

        trace_data = {
            "orchestrator": "chat.langgraph.v2",
            "session_id": state.session_id,
            "tenant_id": state.tenant_id,
            "broker_user_id": state.broker_user_id,
            "client_id": state.client_id,
            "intent": state.intent,
            "intent_confidence": state.intent_confidence,
            "history_count": len(state.history),
            "prompt_key": prompt_key,
            "prompt_version": prompt_version,
            "model_name": get_settings().llm_model,
            "latency_ms": round((time.perf_counter() - state.start_time) * 1000),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        
        if state.search_context:
            trace_data["search_query_id"] = state.search_context.get("query_id")
            if "items" in state.search_context:
                trace_data["context_listings"] = state.search_context["items"]

        state.trace_meta.update(trace_data)
        state.append_trace("trace_builder.done")
        logger.info("[build_trace_node] Completed in %.3fs", time.perf_counter() - t_start)
        return state

    # ── Router function ─────────────────────────────

    def route_by_intent(state: ChatOrchestrationState) -> str:
        """Route to appropriate context assembly or directly to greeting."""
        intent = state.intent
        if intent == "greeting":
            return "llm_greeting"
        if intent in ("search", "price_check"):
            return "assemble_search"
        if intent == "client_info":
            return "assemble_client"
        # consult or unknown → full context
        return "assemble_full"

    # ── Build graph ─────────────────────────────────

    graph = StateGraph(ChatOrchestrationState)

    # Add nodes
    graph.add_node("load_session", load_session_node)
    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("assemble_search", assemble_search_node)
    graph.add_node("assemble_client", assemble_client_node)
    graph.add_node("assemble_full", assemble_full_node)
    graph.add_node("llm_greeting", llm_greeting_node)
    graph.add_node("llm_with_context", llm_with_context_node)
    graph.add_node("build_trace", build_trace_node)

    # Edges: linear start
    graph.set_entry_point("load_session")
    graph.add_edge("load_session", "classify_intent")

    # Conditional routing based on intent
    graph.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        {
            "llm_greeting": "llm_greeting",
            "assemble_search": "assemble_search",
            "assemble_client": "assemble_client",
            "assemble_full": "assemble_full",
        },
    )

    # After context assembly → LLM
    graph.add_edge("assemble_search", "llm_with_context")
    graph.add_edge("assemble_client", "llm_with_context")
    graph.add_edge("assemble_full", "llm_with_context")

    # All LLM outputs → trace → END
    graph.add_edge("llm_greeting", "build_trace")
    graph.add_edge("llm_with_context", "build_trace")
    graph.add_edge("build_trace", END)

    return graph.compile(checkpointer=checkpointer) if checkpointer is not None else graph.compile()
