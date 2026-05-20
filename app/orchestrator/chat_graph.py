"""LangGraph workflow for chat orchestration with intent-based conditional routing."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from langgraph.graph import END, StateGraph

from app.core.logger import logger
from app.orchestrator.chat_state import ChatOrchestrationState
from app.orchestrator.memory.mem0_service import Mem0Service
from app.orchestrator.memory.memory_policy import MemoryPolicy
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
        if len(content) > 1000:
            content = content[:1000] + "\n... [Nội dung dài đã được rút gọn để tiết kiệm token] ..."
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


# A simple in-memory set to prevent concurrent summary updates for the same session
SUMMARIZING_SESSIONS: set[int] = set()


def build_chat_graph(session_fetcher, client_context_fetcher, search_fetcher, llm, checkpointer=None):
    """Build the LangGraph workflow with intent-based conditional routing."""
    prompt_manager = PromptManager()
    mem0_service = Mem0Service()
    memory_policy = MemoryPolicy(llm)

    # ── Node functions ──────────────────────────────

    def load_session_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[load_session_node] Starting session loading...")
        load_session_state(session_fetcher, state)
        state.message_text = state.message_text.strip()
        
        # Load memories from Mem0 using broker_user_id
        t_mem_start = time.perf_counter()
        memories = mem0_service.search(state.message_text, user_id=str(state.broker_user_id))
        state.memories = memories
        logger.info(
            "[load_session_node] Mem0 search completed in %.3fs (found %d memories)",
            time.perf_counter() - t_mem_start,
            len(memories)
        )

        state.append_trace("session_loader.done", memories_count=len(memories))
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
        context: dict[str, Any] = {
            "message": state.message_text,
            "history": _format_history(state.history),
            "summary": state.session_context.get("summary_text") or "Không có tóm tắt hội thoại trước đó.",
            "memories": "\n- ".join(state.memories) if state.memories else "Không có ký ức liên quan.",
        }
        messages = prompt_manager.render_messages("chat_greeting", context)
        if llm is not None:
            state.response_text = llm.invoke_messages(messages)
        else:
            state.response_text = "Xin chào! Tôi là AI Copilot hỗ trợ broker bất động sản."
        state.append_trace("llm.greeting")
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

        context: dict[str, Any] = {
            "message": state.message_text,
            "history": _format_history(state.history),
            "summary": state.session_context.get("summary_text") or "Không có tóm tắt hội thoại trước đó.",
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
        state.append_trace("llm.generate", intent=state.intent, prompt_key=prompt_key)
        logger.info(
            "[llm_with_context_node] Completed in %.3fs. Response snippet: '%s'",
            time.perf_counter() - t_start,
            (state.response_text or "")[:80].replace('\n', ' ')
        )
        return state

    def update_memories_and_summary_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        """Extract memory candidates, store them, and periodically summarize the session."""
        t_start = time.perf_counter()
        logger.info("[update_memories_and_summary_node] Starting memory extraction and summary checks...")
        
        import threading

        def run_background_updates(
            broker_user_id: int,
            session_id: int,
            user_message_id: int | None,
            message_text: str,
            response_text: str,
        ):
            from app.database.session import SessionLocal
            from app.repositories.chat_repository import ChatDatabaseService
            db_session = SessionLocal()
            try:
                db_service = ChatDatabaseService(db_session)
                
                # 1. Long-term memory extraction and saving
                if response_text:
                    t_mem_start = time.perf_counter()
                    candidates = memory_policy.extract_candidates(message_text, response_text)
                    logger.info(
                        "[bg-update] Extracted %d memory candidates in %.3fs",
                        len(candidates),
                        time.perf_counter() - t_mem_start
                    )
                    if candidates:
                        t_mem_add = time.perf_counter()
                        mem0_service.add(candidates, user_id=str(broker_user_id))
                        logger.info(
                            "[bg-update] Saved candidates to Mem0 in %.3fs",
                            time.perf_counter() - t_mem_add
                        )

                # 2. Short-term summary generation (every 5 turns = 10 messages)
                session = db_service.find_session_by_id(session_id)
                if session:
                    context_json = session.context_json or {}
                    summary_cursor_id = context_json.get("summary_cursor_id", 0)

                    # Count messages in DB with ID > summary_cursor_id
                    pending_count = db_service.count_messages_since_summary(session_id, summary_cursor_id)
                    logger.info("[bg-update] Messages since last summary: %d (threshold is 10 = 5 turns)", pending_count)

                    if pending_count >= 10:
                        if session_id in SUMMARIZING_SESSIONS:
                            logger.info("[bg-update] Summary update already in progress for session %d, skipping.", session_id)
                            return
                        SUMMARIZING_SESSIONS.add(session_id)
                        try:
                            t_sum_start = time.perf_counter()
                            logger.info("[bg-update] Triggering conversation summary update...")

                            # Lấy đúng các tin nhắn SAU checkpoint (chưa được tóm tắt)
                            unsummarized_msgs = db_service.get_messages_since_cursor(session_id, summary_cursor_id)

                            conversation_msgs = []
                            last_msg_id = summary_cursor_id
                            for msg in unsummarized_msgs:
                                content = msg.content
                                # Chỉ cắt ngắn response AI dài (> 1000 ký tự), giữ nguyên query người dùng
                                if msg.sender_type == "assistant" and len(content) > 1000:
                                    content = content[:1000] + "\n... [Nội dung dài đã được rút gọn để tiết kiệm token] ..."
                                conversation_msgs.append({"role": msg.sender_type, "content": content})
                                last_msg_id = max(last_msg_id, msg.id)

                            # Thêm response hiện tại vào batch (chưa được lưu DB khi thread chạy)
                            if response_text:
                                truncated = response_text[:1000] + "\n... [Nội dung dài đã được rút gọn để tiết kiệm token] ..." if len(response_text) > 1000 else response_text
                                conversation_msgs.append({"role": "assistant", "content": truncated})

                            conversation_text = "\n".join([
                                f"{'Broker' if m['role'] == 'user' else 'AI'}: {m['content']}"
                                for m in conversation_msgs
                            ])

                            old_summary = session.summary_text or ""
                            summary_prompt = (
                                "Hãy tạo tóm tắt mới từ tóm tắt cũ và đoạn hội thoại mới. "
                                "Giữ ngắn gọn, rõ ràng, chỉ giữ thông tin quan trọng: tên, sở thích, mục tiêu, ràng buộc của người dùng.\n"
                                f"Tóm tắt cũ: {old_summary or 'trống'}\n"
                                f"Đoạn hội thoại mới (chưa tóm tắt):\n{conversation_text}"
                            )
                            new_summary = llm.invoke(summary_prompt)
                            db_service.update_summary(session, new_summary)

                            # Cập nhật cursor = ID của tin nhắn MỚI NHẤT trong lô vừa tóm tắt
                            if last_msg_id > summary_cursor_id:
                                context_json["summary_cursor_id"] = last_msg_id
                                session.context_json = context_json

                            db_service.flush()
                            db_session.commit()
                            logger.info(
                                "[bg-update] Summary done in %.3fs. Cursor moved: %d → %d. Snippet: '%s'",
                                time.perf_counter() - t_sum_start,
                                summary_cursor_id,
                                last_msg_id,
                                new_summary[:100].replace('\n', ' ')
                            )
                        except Exception as e:
                            logger.error("[bg-update] Error updating conversation summary: %s", e)
                        finally:
                            SUMMARIZING_SESSIONS.discard(session_id)

            except Exception as e:
                logger.error("[bg-update] General exception in background update thread: %s", e)
            finally:
                db_session.close()

        bg_thread = threading.Thread(
            target=run_background_updates,
            args=(
                state.broker_user_id,
                state.session_id,
                state.user_message_id,
                state.message_text,
                state.response_text,
            ),
            daemon=True
        )
        bg_thread.start()

        logger.info("[update_memories_and_summary_node] Dispatched to background thread in %.3fs", time.perf_counter() - t_start)
        return state

    def build_trace_node(state: ChatOrchestrationState) -> ChatOrchestrationState:
        t_start = time.perf_counter()
        logger.info("[build_trace_node] Starting trace builder...")
        trace_data = {
            "orchestrator": "chat.langgraph.v2",
            "session_id": state.session_id,
            "tenant_id": state.tenant_id,
            "client_id": state.client_id,
            "intent": state.intent,
            "intent_confidence": state.intent_confidence,
            "history_count": len(state.history),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        
        # Attach the actual listings to the response metadata if search context exists
        if state.search_context and "items" in state.search_context:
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
    graph.add_node("update_memories_and_summary", update_memories_and_summary_node)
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

    # All LLM outputs → update memories/summary → trace → END
    graph.add_edge("llm_greeting", "update_memories_and_summary")
    graph.add_edge("llm_with_context", "update_memories_and_summary")
    graph.add_edge("update_memories_and_summary", "build_trace")
    graph.add_edge("build_trace", END)

    return graph.compile(checkpointer=checkpointer) if checkpointer is not None else graph.compile()
