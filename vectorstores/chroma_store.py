from __future__ import annotations
from typing import List, Tuple


class InMemoryChromaMock:
    def __init__(self):
        self._data: List[Tuple[str, str]] = []

    def add(self, text: str, source: str = "local") -> None:
        self._data.append((text, source))

    def search(self, query: str, k: int = 3) -> List[Tuple[str, str, float]]:
        scored: List[Tuple[str, str, float]] = []
        q = (query or "").lower()
        for t, src in self._data:
            score = 1.0 if q and q in t.lower() else 0.0
            scored.append((t, src, score))
        scored.sort(key=lambda x: x[2], reverse=True)
        return scored[: max(0, k)]
