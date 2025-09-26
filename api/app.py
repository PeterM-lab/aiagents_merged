from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.config import settings
from core.history import HistoryRepository
from core.logging import setup_logging, get_logger
from services.orchestrator import ChatOrchestrator
# Заглушка
from llm.dummy import DummyLLM

setup_logging(settings.LOG_LEVEL)
log = get_logger("api")


class ChatRequest(BaseModel):
    channel: str = Field(..., examples=["web", "telegram"])
    user_id: str = Field(..., examples=["u-123"])
    text: str


class ChatResponse(BaseModel):
    parts: List[str]
    provider: str = "stub"



@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.hist = HistoryRepository()
    app.state.orch = ChatOrchestrator(
        history=app.state.hist,
        rag_enabled=settings.RAG_ENABLED,
        llm=DummyLLM(),
    )
    yield
    app.state.orch = None
    app.state.hist = None


def create_app() -> FastAPI:
    app = FastAPI(title="AI Agent Core API", version="0.1.0", lifespan=lifespan)

    allow_origins = settings.CORS_ORIGINS or []
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins if allow_origins else ["http://localhost:3000"],
        allow_credentials=bool(allow_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.post("/v1/chat", response_model=ChatResponse)
    def chat(req: ChatRequest):
        if not getattr(app.state, "orch", None):
            raise HTTPException(status_code=503, detail="Orchestrator not initialized")
        try:
            parts = app.state.orch.reply(req.channel, req.user_id, req.text)
            return ChatResponse(parts=parts)
        except HTTPException:
            raise
        except Exception:
            log.exception("Ошибка в /v1/chat")
            raise HTTPException(status_code=500, detail="Internal error")

    @app.get("/healthz", response_model=dict)
    def healthz():
        return {
            "status": "ok",
            "orch_initialized": bool(getattr(app.state, "orch", None)),
            "hist_initialized": bool(getattr(app.state, "hist", None)),
        }

    STATIC_DIR = Path(__file__).parent / "static"
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

        @app.get("/")
        def index():
            index_file = STATIC_DIR / "index.html"
            if not index_file.exists():
                raise HTTPException(status_code=404, detail="index.html not found")
            return FileResponse(index_file)

    return app


app = create_app()
