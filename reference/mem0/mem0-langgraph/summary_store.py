import os

from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from database import PostgresChatStore


class SummaryStore:
    def __init__(self) -> None:
        self.store = PostgresChatStore()
        self.llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite"), temperature=0)

    def ensure_tables(self) -> None:
        with self.store.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS chat_summaries (
                        user_id BIGINT PRIMARY KEY,
                        summary TEXT NOT NULL DEFAULT '',
                        pending_turns INTEGER NOT NULL DEFAULT 0,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
            conn.commit()

    def get_state(self, user_id: int) -> tuple[str, int]:
        with self.store.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT summary, pending_turns FROM chat_summaries WHERE user_id = %s", (user_id,))
                row = cur.fetchone()
        if row:
            return row[0], row[1]
        return "", 0

    def get_summary(self, user_id: int) -> str:
        summary, _ = self.get_state(user_id)
        return summary

    def increment_turns(self, user_id: int) -> int:
        summary, pending_turns = self.get_state(user_id)
        pending_turns += 1
        with self.store.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO chat_summaries (user_id, summary, pending_turns, updated_at)
                    VALUES (%s, %s, %s, NOW())
                    ON CONFLICT (user_id)
                    DO UPDATE SET pending_turns = EXCLUDED.pending_turns, updated_at = NOW()
                    """,
                    (user_id, summary, pending_turns),
                )
            conn.commit()
        return pending_turns

    def reset_turns(self, user_id: int) -> None:
        summary, _ = self.get_state(user_id)
        with self.store.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO chat_summaries (user_id, summary, pending_turns, updated_at)
                    VALUES (%s, %s, 0, NOW())
                    ON CONFLICT (user_id)
                    DO UPDATE SET pending_turns = 0, updated_at = NOW()
                    """,
                    (user_id, summary),
                )
            conn.commit()

    def update_summary(self, user_id: int, recent_messages: list[dict]) -> str:
        old_summary = self.get_summary(user_id)
        conversation_text = "\n".join([f"{m['role']}: {m['content']}" for m in recent_messages])
        prompt = (
            "Hãy tạo tóm tắt mới từ tóm tắt cũ và đoạn hội thoại mới. Giữ ngắn gọn, rõ ràng, chỉ giữ thông tin quan trọng, sở thích, mục tiêu, ràng buộc của người dùng.\n"
            f"Tóm tắt cũ: {old_summary or 'trống'}\n"
            f"Đoạn hội thoại mới:\n{conversation_text}"
        )
        response = self.llm.invoke([HumanMessage(content=prompt)])
        summary = response.content.strip()

        with self.store.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO chat_summaries (user_id, summary, pending_turns, updated_at)
                    VALUES (%s, %s, 0, NOW())
                    ON CONFLICT (user_id)
                    DO UPDATE SET summary = EXCLUDED.summary, pending_turns = 0, updated_at = NOW()
                    """,
                    (user_id, summary),
                )
            conn.commit()

        return summary
