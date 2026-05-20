"""Memory Policy to extract candidate memories from chat conversations."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.orchestrator.providers.base import BaseLLMProvider


class MemoryPolicy:
    def __init__(self, llm: BaseLLMProvider) -> None:
        self.llm = llm

    def extract_candidates(self, user_message: str, answer: str) -> list[dict[str, str]]:
        """Extract candidate memories from the current chat turn."""
        prompt = (
            "Hãy trích xuất các thông tin thật sự đáng nhớ từ đoạn hội thoại.\n"
            "Chỉ lấy các thông tin khách quan, sở thích cụ thể, ngân sách, vị trí quan tâm của khách hàng, hoặc ghi chú công việc lâu dài.\n"
            "Không lấy câu chào hỏi xã giao, câu đùa hoặc thông tin vụn vặt tạm thời.\n"
            "Trả về mỗi dòng một ý ngắn gọn, rõ ràng bằng tiếng Việt. Nếu không có thông tin gì đáng nhớ thì trả về 'trống'.\n\n"
            f"User: {user_message}\n"
            f"Assistant: {answer}"
        )
        try:
            response = self.llm.invoke(prompt)
            lines = [line.strip("- •\t ") for line in response.splitlines()]
            facts = [line for line in lines if line and line != "trống"]
            return [{"role": "user", "content": fact} for fact in facts]
        except Exception as e:
            print(f"Error extracting memory candidates: {e}")
            return []
