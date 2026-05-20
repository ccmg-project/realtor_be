"""LangGraph workflow for chat orchestration with intent-based conditional routing."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from langgraph.graph import END, StateGraph

from app.orchestrator.chat_state import ChatOrchestrationState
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
    return "\n".join(
        f"{'Broker' if item['sender_type'] == 'user' else 'AI Copilot'}: {item['content']}"
        for item in history
    )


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

    # ── Node functions ──────────────────────────────

    def load_session_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        load_session_state(session_fetcher, state)
        state.message_text = state.message_text.strip()
        state.append_trace("session_loader.done")
        return state

    def classify_intent_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        classify_intent(llm, prompt_manager, state)
        return state

    def assemble_search_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        assemble_search_context(client_context_fetcher, search_fetcher, state)
        state.append_trace("context_assembler.search_only")
        return state

    def assemble_client_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        assemble_client_context(client_context_fetcher, search_fetcher, state)
        state.append_trace("context_assembler.client_only")
        return state

    def assemble_full_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        assemble_full_context(client_context_fetcher, search_fetcher, state)
        state.append_trace("context_assembler.full")
        return state

    def llm_greeting_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        """Lightweight greeting — no context needed."""
        messages = prompt_manager.render_messages("chat_greeting", {"message": state.message_text})
        if llm is not None:
            state.response_text = llm.invoke_messages(messages)
        else:
            state.response_text = "Xin chào! Tôi là AI Copilot hỗ trợ broker bất động sản."
        state.append_trace("llm.greeting")
        return state

    def llm_with_context_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        """LLM node that uses the appropriate prompt based on intent."""
        prompt_key = _INTENT_PROMPT_MAP.get(state.intent, "chat_consult")

        context: dict[str, Any] = {
            "message": state.message_text,
            "history": _format_history(state.history),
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
        state.append_trace("llm.generate", intent=state.intent, prompt_key=prompt_key)
        return state

    def build_trace_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        state.trace_meta.update(
            {
                "orchestrator": "chat.langgraph.v2",
                "session_id": state.session_id,
                "tenant_id": state.tenant_id,
                "client_id": state.client_id,
                "intent": state.intent,
                "intent_confidence": state.intent_confidence,
                "history_count": len(state.history),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        state.append_trace("trace_builder.done")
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
