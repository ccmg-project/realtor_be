import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from app.database import get_session
from app.orchestrator.prompt_manager import PromptManager
from app.orchestrator.providers.model_router import ModelRouter
from app.orchestrator.nodes.intent_classifier import INTENT_SCHEMA, VALID_INTENTS, DEFAULT_INTENT

def test_intent_classification():
    router = ModelRouter()
    llm = router.get_provider()
    prompt_manager = PromptManager()
    
    queries = [
        "chào bạn",
        "Chào bạn!",
        "chào bạn, tôi muốn hỏi chút",
        "Bạn khỏe không?",
        "Bạn là ai?",
        "Bạn có thể làm được gì?",
        "Thống kê giao dịch tháng này",
        "Thời tiết hôm nay thế nào?",
        "cảm ơn bạn nhiều nhé",
        "ok cảm ơn ad",
    ]
    
    for q in queries:
        print(f"\nQuery: '{q}'")
        messages = prompt_manager.render_messages(
            "intent_classifier",
            {
                "history": "Không có lịch sử.",
                "message": q,
            },
        )
        try:
            # Let's see what invoke_structured returns
            result = llm.invoke_structured(messages, INTENT_SCHEMA)
            print(f"  Structured result: {result}")
            intent = result.get("intent")
            confidence = result.get("confidence")
            reasoning = result.get("reasoning")
            print(f"  Parsed: intent='{intent}', confidence={confidence}, reasoning='{reasoning}'")
        except Exception as e:
            print(f"  Error: {e}")

if __name__ == "__main__":
    test_intent_classification()
