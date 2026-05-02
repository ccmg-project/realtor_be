import os

from dotenv import load_dotenv

from database import PostgresChatStore
from graph import build_graph
from summary_store import SummaryStore

load_dotenv()

def main() -> None:
    user_id = int(os.getenv("USER_ID", "1"))
    store = PostgresChatStore()
    summary_store = SummaryStore()
    store.ensure_tables()
    summary_store.ensure_tables()

    graph = build_graph()

    print("Bắt đầu chat. Gõ 'exit' để thoát.\n")
    while True:
        user_message = input("Bạn: ").strip()
        if user_message.lower() in {"exit", "quit"}:
            break

        state = graph.invoke(
            {
                "user_id": user_id,
                "user_message": user_message,
                "recent_messages": [],
                "memories": [],
                "answer": "",
                "memory_candidates": [],
            }
        )
        print(f"Trợ lý: {state['answer']}\n")


if __name__ == "__main__":
    main()
