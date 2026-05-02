from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI


class MemoryPolicy:
    def __init__(self, model_name: str) -> None:
        self.llm = ChatGoogleGenerativeAI(model=model_name, temperature=0)

    def extract_candidates(self, user_message: str, answer: str) -> list[dict]:
        prompt = (
            "Hãy trích xuất các thông tin thật sự đáng nhớ từ đoạn hội thoại. "
            "Chỉ lấy các fact ổn định, hữu ích lâu dài, không lấy câu xã giao. "
            "Trả về mỗi dòng một ý ngắn gọn. Nếu không có gì đáng nhớ thì để trống.\n"
            f"User: {user_message}\n"
            f"Assistant: {answer}"
        )
        response = self.llm.invoke([HumanMessage(content=prompt)])
        lines = [line.strip("- •\t ") for line in response.content.splitlines()]
        facts = [line for line in lines if line]
        return [{"role": "user", "content": fact} for fact in facts]
