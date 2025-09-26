from __future__ import annotations
from typing import List
from .base import BaseLLM

class DummyLLM(BaseLLM):
    # Возвращает ответ по последнему user-сообщению
    def chat(self, messages: List[dict]) -> str:
        last = next((m for m in reversed(messages) if m.get("role") == "user"), None)
        user_text = (last or {}).get("content", "")
        return f"[DUMMY] {user_text}"
