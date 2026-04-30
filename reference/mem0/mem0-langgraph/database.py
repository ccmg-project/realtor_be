import os
from dataclasses import dataclass
from typing import List
from dotenv import load_dotenv

load_dotenv()

import psycopg


@dataclass
class ChatMessage:
    role: str
    content: str


class PostgresChatStore:
    def __init__(self) -> None:
        self.database_url = os.getenv("DATABASE_URL", "")
        if not self.database_url:
            raise ValueError("Thiếu DATABASE_URL")

    def connect(self):
        return psycopg.connect(self.database_url)

    def ensure_tables(self) -> None:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS chat_messages (
                        id BIGSERIAL PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                cur.execute(
                    "CREATE INDEX IF NOT EXISTS idx_chat_messages_user_id ON chat_messages (user_id, id DESC)"
                )
            conn.commit()

    def add_message(self, user_id: int, role: str, content: str) -> None:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO chat_messages (user_id, role, content) VALUES (%s, %s, %s)",
                    (user_id, role, content),
                )
            conn.commit()

    def get_recent_messages(self, user_id: int, limit: int = 10) -> List[ChatMessage]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT role, content
                    FROM chat_messages
                    WHERE user_id = %s
                    ORDER BY id DESC
                    LIMIT %s
                    """,
                    (user_id, limit),
                )
                rows = cur.fetchall()[::-1]
        return [ChatMessage(role=row[0], content=row[1]) for row in rows]
