import os
from typing import TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

from database import ChatMessage, PostgresChatStore
from mem0_client import Mem0Service
from memory_policy import MemoryPolicy
from summary_store import SummaryStore


SUMMARY_THRESHOLD = 10


class ChatState(TypedDict):
    user_id: int
    user_message: str
    recent_messages: list[ChatMessage]
    summary: str
    pending_turns: int
    memories: list[str]
    answer: str
    memory_candidates: list[dict]


store = PostgresChatStore()
summary_store = SummaryStore()
mem0 = Mem0Service()
policy = MemoryPolicy(os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite"))
llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite"), temperature=0)


def load_context(state: ChatState) -> ChatState:
    recent_messages = store.get_recent_messages(state["user_id"], limit=8)
    summary, pending_turns = summary_store.get_state(state["user_id"])
    memories = mem0.search(state["user_message"], user_id=str(state["user_id"]))
    memory_texts = []
    for item in memories.get("results", []) if isinstance(memories, dict) else memories:
        if isinstance(item, dict):
            memory_texts.append(str(item.get("memory") or item.get("text") or item.get("content") or ""))
        else:
            memory_texts.append(str(item))
    return {
        **state,
        "recent_messages": recent_messages,
        "summary": summary,
        "pending_turns": pending_turns,
        "memories": [x for x in memory_texts if x],
    }


def generate_answer(state: ChatState) -> ChatState:
    messages: list[BaseMessage] = [
        SystemMessage(
            content=(
                "Bạn là trợ lý chatbot. Trả lời ngắn gọn, rõ ràng, dễ hiểu. "
                "Ưu tiên dùng summary hội thoại và memory liên quan nếu có."
            )
        )
    ]

    if state["summary"]:
        messages.append(SystemMessage(content=f"Summary hội thoại trước đó:\n{state['summary']}"))

    for item in state["recent_messages"]:
        if item.role == "user":
            messages.append(HumanMessage(content=item.content))
        else:
            messages.append(AIMessage(content=item.content))

    if state["memories"]:
        messages.append(SystemMessage(content="Memory liên quan:\n- " + "\n- ".join(state["memories"])))

    messages.append(HumanMessage(content=state["user_message"]))
    response = llm.invoke(messages)
    return {**state, "answer": response.content}


def update_memory(state: ChatState) -> ChatState:
    candidates = policy.extract_candidates(state["user_message"], state["answer"])
    if candidates:
        mem0.add(candidates, user_id=str(state["user_id"]))
    return {**state, "memory_candidates": candidates}


def persist_memory(state: ChatState) -> ChatState:
    store.add_message(state["user_id"], "user", state["user_message"])
    store.add_message(state["user_id"], "assistant", state["answer"])

    pending_turns = summary_store.increment_turns(state["user_id"])
    if pending_turns >= SUMMARY_THRESHOLD:
        recent_messages = store.get_recent_messages(state["user_id"], limit=SUMMARY_THRESHOLD * 2)
        summary_store.update_summary(
            state["user_id"],
            [{"role": m.role, "content": m.content} for m in recent_messages],
        )
        pending_turns = 0

    return {**state, "pending_turns": pending_turns}


def build_graph():
    graph = StateGraph(ChatState)
    graph.add_node("load_context", load_context)
    graph.add_node("generate_answer", generate_answer)
    graph.add_node("update_memory", update_memory)
    graph.add_node("persist_memory", persist_memory)
    graph.set_entry_point("load_context")
    graph.add_edge("load_context", "generate_answer")
    graph.add_edge("generate_answer", "update_memory")
    graph.add_edge("update_memory", "persist_memory")
    graph.add_edge("persist_memory", END)
    return graph.compile()
