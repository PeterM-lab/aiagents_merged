# llm/base.py
from __future__ import annotations
from typing import List, Protocol

class BaseLLM(Protocol):
    def chat(self, messages: List[dict]) -> str: ...
