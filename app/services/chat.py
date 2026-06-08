"""Chat business logic service."""
from __future__ import annotations

import threading
import time
from fastapi import Depends

from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.orchestrator.llm_orchestrator import ChatOrchestrator
from app.repositories.audit_repository import AuditDatabaseService, build_audit_db
from app.repositories.chat_repository import ChatDatabaseService, build_chat_db
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate, ChatSessionUpdate
from app.security.exceptions import ChatForbiddenError, ChatNotFoundError, ChatValidationError
from app.services.client import ClientService, get_client_service
from app.services.search import SearchService, get_search_service
from app.core.logger import logger
from app.orchestrator.memory_summary import extract_recommended_listings

SUMMARIZING_SESSIONS: set[int] = set()


class ChatService:
    """Service layer for chat session lifecycle and chat agent orchestration."""

    def __init__(self, db: ChatDatabaseService, client_service: ClientService, search_service: SearchService, audit_db: AuditDatabaseService | None = None) -> None:
        self.db = db
        self.client_service = client_service
        self.search_service = search_service
        self.audit_db = audit_db
        self.orchestrator = ChatOrchestrator(self, client_service, search_service)

    def create_session(self, current_user: User, payload: ChatSessionCreate) -> ChatSession:
        self._ensure_tenant_scope(current_user)
        if payload.client_id is not None and payload.client_id < 1:
            raise ChatValidationError("Invalid client_id")

        logger.info("[ChatService] Creating session for broker %s in tenant %s (client_id: %s)", current_user.id, current_user.tenant_id, payload.client_id)
        session = self.db.create(
            {
                "tenant_id": current_user.tenant_id,
                "broker_user_id": current_user.id,
                "client_id": payload.client_id,
                "title": payload.title,
                "status": "active",
                "summary_text": None,
                "context_json": payload.context_json or {},
            }
        )
        self.db.commit()
        self.db.refresh(session)
        logger.info("[ChatService] Created session id %s for broker %s", session.id, current_user.id)
        return session

    def list_sessions(self, current_user: User, limit: int = 20, offset: int = 0) -> tuple[list[ChatSession], int]:
        self._ensure_tenant_scope(current_user)
        items = self.db.list_sessions_by_broker(current_user.id, current_user.tenant_id, limit=limit, offset=offset)
        total = self.db.count_sessions_by_broker(current_user.id, current_user.tenant_id)
        return items, total

    def get_session(self, current_user: User, session_id: int) -> ChatSession:
        session = self.db.find_session_by_id(session_id)
        if not session or session.tenant_id != current_user.tenant_id:
            raise ChatNotFoundError(session_id)
        self._enforce_ownership(current_user, session)
        return session

    def get_session_by_scope(self, tenant_id: int, broker_user_id: int, session_id: int) -> ChatSession:
        session = self.db.find_session_by_id(session_id)
        if not session or session.tenant_id != tenant_id or session.broker_user_id != broker_user_id:
            raise ChatNotFoundError(session_id)
        return session

    def list_messages(self, current_user: User, session_id: int, limit: int = 20) -> list[ChatMessage]:
        self.get_session(current_user, session_id)
        return self.db.get_recent_messages(session_id, limit=limit)

    def orchestrate_message(self, current_user: User, payload: ChatMessageCreate) -> ChatMessage:
        t0 = time.perf_counter()
        logger.info("[ChatService] Starting orchestration for session %s (message snippet: '%s')", payload.session_id, payload.content[:60])
        session = self.get_session(current_user, payload.session_id)
        self._enforce_ownership(current_user, session)
        user_message = self._create_user_message(current_user, session.id, payload)
        self.db.commit()
        self.db.refresh(user_message)
        response_state = self.orchestrator.process_message(
            session_id=session.id,
            message_text=user_message.content,
            current_user=current_user,
            user_message_id=user_message.id,
        )
        assistant_message = self.db.create(
            {
                "session_id": session.id,
                "sender_type": "assistant",
                "sender_user_id": current_user.id,
                "message_type": "text",
                "content": response_state.response_text,
                "meta_data": response_state.trace_meta,
            }
        )
        self.db.commit()
        self.db.refresh(assistant_message)

        # Auto-link listings recommended by AI to the client in CRM
        if session.client_id is not None and response_state.search_context:
            recommended_ids = extract_recommended_listings(
                response_state.response_text, response_state.search_context
            )
            for lid in recommended_ids:
                try:
                    self.client_service.link_listing(
                        current_user=current_user,
                        client_id=session.client_id,
                        listing_id=lid,
                        message=f"Được gợi ý tự động qua AI Copilot (Session {session.id})"
                    )
                except Exception as link_err:
                    logger.warning("[ChatService] Failed to auto-link listing %s to client %s: %s", lid, session.client_id, link_err)

        # Trigger background memory/summary update after parent transaction is committed
        self.trigger_background_memory_updates(
            broker_user_id=current_user.id,
            session_id=session.id,
            user_message_id=user_message.id,
            message_text=user_message.content,
            response_text=assistant_message.content,
        )
        logger.info("[ChatService] Orchestration completed for session %s in %.3fs", session.id, time.perf_counter() - t0)
        return assistant_message

    async def orchestrate_message_stream(
        self, current_user: User, payload: ChatMessageCreate
    ) -> AsyncGenerator[str, None]:
        import anyio
        import json
        from typing import AsyncGenerator
        from app.orchestrator.chat_state import ChatOrchestrationState
        from app.schemas.chat import ChatMessageResponse
        
        t0 = time.perf_counter()
        logger.info("[ChatService] Starting orchestrate_message_stream for session %s (message snippet: '%s')", payload.session_id, payload.content[:60])
        
        try:
            # 1. Retrieve session and enforce ownership
            session = await anyio.to_thread.run_sync(self.get_session, current_user, payload.session_id)
            await anyio.to_thread.run_sync(self._enforce_ownership, current_user, session)
            
            # 2. Create user message
            user_message = await anyio.to_thread.run_sync(self._create_user_message, current_user, session.id, payload)
            await anyio.to_thread.run_sync(self.db.commit)
            await anyio.to_thread.run_sync(self.db.refresh, user_message)
            
            # 3. Build graph state
            state = ChatOrchestrationState(
                session_id=session.id,
                tenant_id=session.tenant_id,
                broker_user_id=session.broker_user_id,
                client_id=session.client_id,
                message_text=user_message.content,
                user_message_id=user_message.id,
            )
            
            accumulated_text = ""
            final_output_state = None
            
            try:
                # 4. Stream events from LangGraph
                async for event in self.orchestrator.graph.astream_events(state, version="v2"):
                    event_type = event["event"]
                    name = event["name"]
                    node = event["metadata"].get("langgraph_node")
                    
                    # If intent classification node finishes, yield intent event
                    if event_type == "on_chain_end" and name == "classify_intent":
                        output = event["data"].get("output")
                        if output:
                            intent_val = getattr(output, "intent", None) or (output.get("intent") if isinstance(output, dict) else None)
                            if intent_val:
                                confidence_val = getattr(output, "intent_confidence", 1.0) or (output.get("intent_confidence", 1.0) if isinstance(output, dict) else 1.0)
                                intent_data = {
                                    "intent": intent_val,
                                    "confidence": confidence_val
                                }
                                yield f"event: intent\ndata: {json.dumps(intent_data, ensure_ascii=False)}\n\n"
                    
                    # If chat model streams tokens on generation nodes, yield token events
                    elif event_type == "on_chat_model_stream" and node in ("llm_greeting", "llm_with_context"):
                        chunk = event["data"]["chunk"]
                        token = getattr(chunk, "content", "")
                        if token:
                            accumulated_text += token
                            token_data = {"text": token}
                            yield f"event: token\ndata: {json.dumps(token_data, ensure_ascii=False)}\n\n"
                            
                    elif event_type == "on_chain_end" and name == "LangGraph":
                        final_output_state = event["data"].get("output")
            finally:
                # 5. Resolve final response state
                if final_output_state:
                    if isinstance(final_output_state, dict):
                        defaults = {f.name: getattr(state, f.name) for f in state.__dataclass_fields__.values()}
                        defaults.update(final_output_state)
                        response_state = ChatOrchestrationState(**defaults)
                    else:
                        response_state = final_output_state
                else:
                    response_state = state
                    response_state.response_text = accumulated_text
                    
                # 6. Save assistant message
                if accumulated_text or response_state.response_text:
                    assistant_message = await anyio.to_thread.run_sync(
                        self.db.create,
                        {
                            "session_id": session.id,
                            "sender_type": "assistant",
                            "sender_user_id": current_user.id,
                            "message_type": "text",
                            "content": response_state.response_text or accumulated_text,
                            "meta_data": response_state.trace_meta,
                        }
                    )
                    await anyio.to_thread.run_sync(self.db.commit)
                    await anyio.to_thread.run_sync(self.db.refresh, assistant_message)
                    
                    # 7. Auto-link listings recommended by AI to client
                    if session.client_id is not None and response_state.search_context:
                        recommended_ids = extract_recommended_listings(
                            response_state.response_text or accumulated_text, response_state.search_context
                        )
                        for lid in recommended_ids:
                            try:
                                await anyio.to_thread.run_sync(
                                    self.client_service.link_listing,
                                    current_user,
                                    session.client_id,
                                    lid,
                                    f"Được gợi ý tự động qua AI Copilot (Session {session.id})"
                                )
                            except Exception as link_err:
                                logger.warning("[ChatService] Failed to auto-link listing %s to client %s: %s", lid, session.client_id, link_err)
                    
                    # 8. Trigger memory and summary updates in background
                    await anyio.to_thread.run_sync(
                        self.trigger_background_memory_updates,
                        current_user.id,
                        session.id,
                        user_message.id,
                        user_message.content,
                        assistant_message.content,
                    )
            
            logger.info("[ChatService] orchestrate_message_stream completed for session %s in %.3fs", session.id, time.perf_counter() - t0)
            
            # 9. Yield final message event
            if accumulated_text or response_state.response_text:
                msg_response = await anyio.to_thread.run_sync(ChatMessageResponse.model_validate, assistant_message)
                yield f"event: message\ndata: {msg_response.model_dump_json()}\n\n"
            
        except Exception as e:
            logger.exception("[ChatService] Error in orchestrate_message_stream")
            err_data = {"detail": str(e)}
            yield f"event: error\ndata: {json.dumps(err_data, ensure_ascii=False)}\n\n"

    def trigger_background_memory_updates(
        self,
        broker_user_id: int,
        session_id: int,
        user_message_id: int | None,
        message_text: str,
        response_text: str,
    ) -> None:
        """Trigger background thread to handle memory candidate extraction and rolling conversation summaries."""
        llm = self.orchestrator.provider

        def run_background_updates():
            import time
            from app.database.session import SessionLocal
            from app.repositories.chat_repository import ChatDatabaseService
            from app.orchestrator.memory.mem0_service import Mem0Service
            from app.orchestrator.memory.memory_policy import MemoryPolicy

            db_session = SessionLocal()
            try:
                db_service = ChatDatabaseService(db_session)
                session = db_service.find_session_by_id(session_id)
                if not session:
                    logger.warning("[bg-update] Session %d not found for background updates.", session_id)
                    return

                mem0_service = Mem0Service()
                memory_policy = MemoryPolicy(llm)

                # 1. Process context switch / scope shift if client_id changed
                from app.orchestrator.memory_summary import (
                    is_large_context_shift,
                    build_memory_scope_key,
                    select_summary_turn_count,
                    select_summary_chunk,
                    get_summary_conversation_text,
                    update_session_checkpoint,
                )
                from app.orchestrator.prompt_manager import PromptManager

                current_scope = build_memory_scope_key(session)
                summary_cursor_id = (session.context_json or {}).get("summary_cursor_id", 0)

                if is_large_context_shift(session):
                    logger.info(
                        "[bg-update] Memory scope changed for session %d, resetting summary and checkpoint (scope=%s).",
                        session_id,
                        current_scope,
                    )
                    mem0_service.refresh_scope(current_scope)

                    # Update DB summary & cursor: clear previous summary since topic changes completely
                    db_service.update_summary(session, None)

                    context_json = dict(session.context_json or {})
                    context_json["summary_cursor_id"] = 0
                    context_json["memory_scope_key"] = current_scope
                    context_json["memory_client_id"] = session.client_id
                    context_json["memory_version"] = 1
                    session.context_json = context_json
                    db_service.flush()
                    db_session.commit()
                    summary_cursor_id = 0

                # 2. Extract and save memory candidates to Mem0
                if response_text:
                    t_mem_add = time.perf_counter()
                    from app.orchestrator.memory_summary import clean_assistant_message
                    # Làm sạch response trước khi truyền vào Mem0:
                    # Mem0 chỉ cần thông tin ngắn gọn để extract client preferences,
                    # không cần đầy đủ mô tả BĐS, bảng so sánh hay giải thích của AI
                    cleaned_response = clean_assistant_message(response_text)
                    messages = [
                        {"role": "user", "content": message_text},
                        {"role": "assistant", "content": cleaned_response}
                    ]
                    mem0_service.add(
                        content=messages,
                        session_id=session_id,
                        client_id=session.client_id,
                        broker_user_id=broker_user_id,
                        infer=True
                    )
                    logger.info(
                        "[bg-update] Processed Mem0 Extraction & Update Phase in %.3fs (scope=%s)",
                        time.perf_counter() - t_mem_add,
                        current_scope,
                    )

                # 3. Handle rolling summary update
                db_session.commit()
                db_session.refresh(session)
                summary_cursor_id = (session.context_json or {}).get("summary_cursor_id", 0)

                summary_turns = select_summary_turn_count(
                    db_service.get_messages_since_cursor(session_id, summary_cursor_id),
                    summary_cursor_id
                )
                pending_count = db_service.count_messages_since_summary(session_id, summary_cursor_id)
                logger.info(
                    "[bg-update] Messages since last summary: %d (%d user turns, threshold is 5 turns)",
                    pending_count,
                    summary_turns,
                )

                if summary_turns < 5:
                    logger.info("[bg-update] Not enough unsummarized turns yet (%d/5).", summary_turns)
                    return

                unsummarized_msgs = db_service.get_messages_since_cursor(session_id, summary_cursor_id)
                chunk = select_summary_chunk(unsummarized_msgs, summary_cursor_id)
                if chunk is None:
                    logger.info("[bg-update] select_summary_chunk returned None, not enough unsummarized messages.")
                    return

                if session_id in SUMMARIZING_SESSIONS:
                    logger.info("[bg-update] Summary update already in progress for session %d, skipping.", session_id)
                    return

                SUMMARIZING_SESSIONS.add(session_id)
                try:
                    t_sum_start = time.perf_counter()
                    logger.info("[bg-update] Triggering conversation summary update...")

                    prompt_manager = PromptManager()
                    import json
                    old_summary_str = "trống"
                    if session.summary_text:
                        old_summary_str = json.dumps(session.summary_text, ensure_ascii=False, indent=2)

                    context = {
                        "old_summary": old_summary_str,
                        "conversation": get_summary_conversation_text(chunk.messages)
                    }
                    summary_messages = prompt_manager.render_messages("chat_summary", context)
                    new_summary = llm.invoke_messages(summary_messages)

                    try:
                        cleaned = new_summary.strip()
                        if cleaned.startswith("```json"):
                            cleaned = cleaned[7:]
                        if cleaned.endswith("```"):
                            cleaned = cleaned[:-3]
                        cleaned = cleaned.strip()
                        new_summary_json = json.loads(cleaned)
                    except Exception as parse_err:
                        logger.warning("[bg-update] Failed to parse LLM summary to JSON: %s. Raw: %s", parse_err, new_summary)
                        new_summary_json = {
                            "customer_name": "N/A",
                            "key_preferences": {"property_type": "N/A", "budget": "N/A", "location": [], "bedrooms": "N/A"},
                            "constraints": "N/A",
                            "discussion_summary": new_summary,
                            "next_action": "N/A"
                        }

                    db_service.update_summary(session, new_summary_json)
                    update_session_checkpoint(session, chunk.last_message_id)
                    db_service.flush()
                    db_session.commit()

                    logger.info(
                        "[bg-update] Summary done in %.3fs. Cursor moved: %d → %d. Snippet: '%s'",
                        time.perf_counter() - t_sum_start,
                        summary_cursor_id,
                        chunk.last_message_id,
                        new_summary[:100].replace('\n', ' '),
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
            daemon=True,
        )
        bg_thread.start()

    def _create_user_message(self, current_user: User, session_id: int, payload: ChatMessageCreate) -> ChatMessage:
        return self.db.create(
            {
                "session_id": session_id,
                "sender_type": "user",
                "sender_user_id": current_user.id,
                "message_type": payload.message_type,
                "content": payload.content,
                "meta_data": payload.meta_data,
            }
        )

    def _ensure_tenant_scope(self, user: User) -> None:
        if user.tenant_id is None:
            raise ChatForbiddenError("Tenant scope required")

    def _enforce_ownership(self, user: User, session: ChatSession) -> None:
        if user.role and user.role.code in ("TENANT_ADMIN", "SUPER_ADMIN"):
            return
        if session.broker_user_id != user.id:
            raise ChatForbiddenError()

    def update_session(self, current_user: User, session_id: int, payload: ChatSessionUpdate) -> ChatSession:
        session = self.get_session(current_user, session_id)
        if payload.title is not None:
            session.title = payload.title
        if payload.client_id is not None:
            if payload.client_id < 1:
                raise ChatValidationError("Invalid client_id")
            session.client_id = payload.client_id
        self.db.commit()
        self.db.refresh(session)
        return session

    def delete_session(self, current_user: User, session_id: int) -> None:
        session = self.get_session(current_user, session_id)
        self.db.soft_delete_session(session)
        self.db.delete_messages_by_session(session_id)
        self.db.commit()

    def reset_memory(self, current_user: User, session_id: int) -> ChatSession:
        session = self.get_session(current_user, session_id)
        session.summary_text = None
        context_json = dict(session.context_json or {})
        context_json["summary_cursor_id"] = 0
        session.context_json = context_json
        self.db.commit()
        self.db.refresh(session)
        return session

    def manual_summarize(self, current_user: User, session_id: int) -> ChatSession:
        """Tóm tắt thủ công 10 tin nhắn gần nhất và cập nhật vào Postgres."""
        session = self.get_session(current_user, session_id)
        self._enforce_ownership(current_user, session)
        
        # Lấy 10 tin nhắn gần nhất
        recent_msgs = self.db.get_recent_messages(session_id, limit=10)
        
        from app.orchestrator.memory_summary import get_summary_conversation_text, update_session_checkpoint
        from app.orchestrator.prompt_manager import PromptManager
        import json
        
        old_summary_str = "trống"
        if session.summary_text:
            old_summary_str = json.dumps(session.summary_text, ensure_ascii=False, indent=2)

        context = {
            "old_summary": old_summary_str,
            "conversation": get_summary_conversation_text(recent_msgs)
        }
        
        prompt_manager = PromptManager()
        summary_messages = prompt_manager.render_messages("chat_summary", context)
        
        llm = self.orchestrator.provider
        new_summary = llm.invoke_messages(summary_messages)

        try:
            cleaned = new_summary.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()
            new_summary_json = json.loads(cleaned)
        except Exception as parse_err:
            logger.warning("[manual-summarize] Failed to parse LLM summary to JSON: %s. Raw: %s", parse_err, new_summary)
            new_summary_json = {
                "customer_name": "N/A",
                "key_preferences": {"property_type": "N/A", "budget": "N/A", "location": [], "bedrooms": "N/A"},
                "constraints": "N/A",
                "discussion_summary": new_summary,
                "next_action": "N/A"
            }

        self.db.update_summary(session, new_summary_json)
        if recent_msgs:
            update_session_checkpoint(session, recent_msgs[-1].id)
            
        self.db.commit()
        self.db.refresh(session)
        return session

    def initialize_aggregated_memory(self, current_user: User, session_id: int) -> ChatSession:
        """Hợp nhất Short-term (CRM), Long-term (Mem0) và Rolling Summary thành Aggregated Memory JSON và lưu Postgres."""
        session = self.get_session(current_user, session_id)
        self._enforce_ownership(current_user, session)
        
        # 1. CRM Context (Short-term)
        crm_str = "Chưa gắn thông tin khách hàng."
        if session.client_id is not None:
            client_ctx = self.client_service.get_client_context(current_user, session.client_id)
            import json
            crm_str = json.dumps(client_ctx.model_dump(mode="json"), ensure_ascii=False, indent=2)
            
        # 2. Memories (Long-term Mem0)
        memories = self.get_session_memories(current_user, session_id)
        mem0_str = "\n- ".join([item.get("memory", "") for item in memories if item.get("memory")]) or "Không có ký ức liên quan."
        
        # 3. Rolling Summary (JSON)
        import json
        summary_str = "Không có tóm tắt hội thoại trước đó."
        if session.summary_text:
            summary_str = json.dumps(session.summary_text, ensure_ascii=False, indent=2)
            
        # Call LLM to aggregate
        from app.orchestrator.prompt_manager import PromptManager
        prompt_manager = PromptManager()
        
        context = {
            "crm_context": crm_str,
            "mem0_memories": mem0_str,
            "rolling_summary": summary_str
        }
        
        messages = prompt_manager.render_messages("chat_aggregate_memory", context)
        llm = self.orchestrator.provider
        result = llm.invoke_messages(messages)
        
        try:
            cleaned = result.strip()
            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()
            aggregated_json = json.loads(cleaned)
        except Exception as parse_err:
            logger.warning("[aggregate-memory] Failed to parse aggregated memory JSON: %s. Raw: %s", parse_err, result)
            aggregated_json = {
                "client_info": {"name": "N/A", "phone": "N/A", "email": "N/A"},
                "consolidated_requirements": {
                    "budget_range": "N/A",
                    "locations": [],
                    "property_details": "N/A",
                    "special_notes": result
                },
                "summary_status": "N/A"
            }
            
        session.aggregated_memory = aggregated_json
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session_memories(self, current_user: User, session_id: int) -> list[dict]:
        session = self.get_session(current_user, session_id)
        from app.orchestrator.memory.mem0_service import Mem0Service
        mem0_service = Mem0Service()
        return mem0_service.get_all(session_id=session.id, client_id=session.client_id)

    def delete_memory(self, current_user: User, memory_id: str) -> None:
        # User permissions should be checked at the router level
        from app.orchestrator.memory.mem0_service import Mem0Service
        mem0_service = Mem0Service()
        mem0_service.delete_memory(memory_id)


def get_chat_service(
    db: ChatDatabaseService = Depends(build_chat_db),
    client_service: ClientService = Depends(get_client_service),
    search_service: SearchService = Depends(get_search_service),
    audit_db: AuditDatabaseService = Depends(build_audit_db),
) -> ChatService:
    return ChatService(db, client_service, search_service, audit_db)
