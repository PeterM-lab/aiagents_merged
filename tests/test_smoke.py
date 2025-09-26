from fastapi.testclient import TestClient
from api.app import app

from llm.dummy import DummyLLM

def test_dummy_llm_returns_prefixed_user_text():
    llm = DummyLLM()
    msgs = [{"role": "system", "content": "sys"},
            {"role": "user", "content": "привет"},
            {"role": "assistant", "content": "ok"}]
    out = llm.chat(msgs)
    assert out == "[DUMMY] привет"

def test_healthz():
    c = TestClient(app)
    r = c.get("/healthz")
    assert r.status_code == 200
    assert r.json().get("status") == "ok"

def test_chat():
    c = TestClient(app)
    r = c.post("/v1/chat", json={"channel": "web", "user_id": "u1", "text": "ping"})
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data.get("parts"), list)
    assert data["parts"][0].startswith("Эхо:")
