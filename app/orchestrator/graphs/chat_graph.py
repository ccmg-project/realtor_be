"""LangGraph workflow for chat orchestration."""
from __future__ import annotations

from datetime import datetime, timezone

from typing import Any

from langgraph.graph import END, StateGraph

from app.orchestrator.context import ContextManager
from app.orchestrator.nodes.context_assembler import assemble_context
from app.orchestrator.nodes.session_loader import load_session_state
from app.orchestrator.prompts import PromptManager
from app.orchestrator.state.chat_state import ChatOrchestrationState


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


def build_chat_graph(session_fetcher, client_context_fetcher, search_fetcher, llm, checkpointer=None):
    """Build the LangGraph workflow for the chat agent."""
    prompt_manager = PromptManager()
    context_manager = ContextManager()

    def load_session_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        load_session_state(session_fetcher, state)
        state.message_text = state.message_text.strip()
        state.append_trace("session_loader.done")
        return state

    def assemble_context_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        assemble_context(client_context_fetcher, search_fetcher, state)
        state.retrieved_context = context_manager.build_context(
            state.session_context,
            state.client_context,
            state.search_context,
            state.history,
        )
        state.append_trace("context_assembler.done")
        return state

    def llm_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        prompt = prompt_manager.render(
            "chat_system",
            {
                "session": state.session_context,
                "client": _format_client(state.client_context),
                "search": _format_search(state.search_context),
                "history": _format_history(state.history),
                "message": state.message_text,
            },
        )
        prompt = "\n\n".join([prompt, f"User message: {state.message_text}"])
        if llm is not None:
            response = llm.invoke(prompt)
            state.response_text = response
        else:
            state.response_text = "Đã nhận yêu cầu chat, nhưng chưa có LLM provider cấu hình."
        state.append_trace("llm.generate", prompt_size=len(prompt))
        return state

    def build_trace_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        state.trace_meta.update(
            {
                "orchestrator": "chat.langgraph.v1",
                "session_id": state.session_id,
                "tenant_id": state.tenant_id,
                "client_id": state.client_id,
                "history_count": len(state.history),
                "context_keys": sorted(state.retrieved_context.keys()),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        state.append_trace("trace_builder.done")
        return state

    graph = StateGraph(ChatOrchestrationState)
    graph.add_node("load_session", load_session_node)
    graph.add_node("assemble_context", assemble_context_node)
    graph.add_node("llm", llm_node)
    graph.add_node("build_trace", build_trace_node)
    graph.set_entry_point("load_session")
    graph.add_edge("load_session", "assemble_context")
    graph.add_edge("assemble_context", "llm")
    graph.add_edge("llm", "build_trace")
    graph.add_edge("build_trace", END)
    return graph.compile(checkpointer=checkpointer) if checkpointer is not None else graph.compile()
