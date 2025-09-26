# services/orchestrator.py
from __future__ import annotations
from typing import List, Optional
from core.history import HistoryRepository
from llm.base import BaseLLM

class ChatOrchestrator:
    def __init__(self, history: HistoryRepository, rag_enabled: bool = False, llm: Optional[BaseLLM] = None):
        self.history = history
        self.rag_enabled = bool(rag_enabled)
        self.llm = llm  

    def toggle_rag(self) -> bool:
        self.rag_enabled = not self.rag_enabled
        return self.rag_enabled

    def reply(self, channel: str, user_id: str, text: str) -> List[str]:
        # 1) сохраняем ввод
        self.history.append_user(channel, user_id, text)
        # 2) формируем контекст
        context = self.history.messages(channel, user_id)
        # 3) если есть LLM — вызываем её; иначе — эхо
        if self.llm:
            answer = self.llm.chat(context)
        else:
            prompt_len = sum(len(m.get("content", "")) for m in context)
            answer = f"Эхо: {text} (контекст {prompt_len} симв.)"
        # 4) сохраняем ответ
        self.history.append_assistant(channel, user_id, answer)
        return [answer]
