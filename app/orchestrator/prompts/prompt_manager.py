"""Versioned prompt registry for chat orchestration."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class PromptTemplate:
    key: str
    version: str
    template: str
    description: str = ""
    enabled: bool = True


class PromptManager:
    def __init__(self) -> None:
        self._prompts = {
            ("chat_system", "v1"): PromptTemplate(
                key="chat_system",
                version="v1",
                description="Base system prompt for broker chat",
                template=(
                    "Bạn là trợ lý AI Copilot hỗ trợ đắc lực cho các Broker (môi giới bất động sản).\n"
                    "Hãy trả lời ngắn gọn, chuyên nghiệp, tập trung vào nhu cầu và bám sát các ngữ cảnh sau đây:\n\n"
                    "=== THÔNG TIN KHÁCH HÀNG ===\n"
                    "{{client}}\n\n"
                    "=== DANH SÁCH BẤT ĐỘNG SẢN PHÙ HỢP ===\n"
                    "{{search}}\n\n"
                    "=== LỊCH SỬ TRAO ĐỔI ===\n"
                    "{{history}}\n\n"
                    "Hãy trả lời Broker dựa trên dữ liệu trên."
                ),
            )
        }

    def get(self, key: str, version: str = "v1") -> PromptTemplate:
        prompt = self._prompts.get((key, version))
        if prompt is None:
            raise KeyError(f"Prompt not found: {key}@{version}")
        return prompt

    def render(self, key: str, context: dict[str, Any], version: str = "v1") -> str:
        prompt = self.get(key, version)
        rendered = prompt.template
        for name, value in context.items():
            rendered = rendered.replace(f"{{{{{name}}}}}", str(value))
        return rendered
