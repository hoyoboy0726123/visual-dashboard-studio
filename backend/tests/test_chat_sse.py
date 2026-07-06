"""對話 SSE 路由測試（TASK-008）。

以 fake LLM 注入 AgentService，驗證 SSE 事件序列與圖表/對話寫入。
"""
import types

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.database import Base, get_session
from app.main import app
from app.routers.chat import get_agent
from app.services.agent_service import AgentService


class FakeLLM:
    def __init__(self, events):
        self._events = events

    def stream_chat(self, system, contents, tools=None, max_output_tokens=4096):
        yield from self._events


CHART_EVENTS = [
    {"type": "text", "delta": "建議用長條圖看月營收。"},
    {
        "type": "function_call",
        "name": "generate_chart",
        "args": {"chart_type": "bar", "echarts_option": {"series": [{"type": "bar"}]}, "title": "月營收"},
    },
]


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def _fk(dbapi, _rec):  # noqa: ANN001
        cur = dbapi.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)

    def _override_session():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_agent] = lambda: AgentService(FakeLLM(CHART_EVENTS))
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_chat_stream_emits_events_and_persists(client):
    did = client.post("/api/dashboards", json={"name": "d"}).json()["id"]
    bid = client.post("/api/blocks", json={"dashboard_id": did}).json()["id"]

    r = client.post(f"/api/blocks/{bid}/chat", json={"message": "幫我畫圖"})
    assert r.status_code == 200
    assert "text/event-stream" in r.headers["content-type"]
    body = r.text
    assert "event: text" in body
    assert "event: chart" in body
    assert "event: done" in body

    detail = client.get(f"/api/blocks/{bid}").json()
    assert detail["active_chart"] is not None
    assert detail["active_chart"]["chart_type"] == "bar"
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
    assert detail["status"] == "done"


def test_chat_unknown_block_404(client):
    r = client.post("/api/blocks/nope/chat", json={"message": "hi"})
    assert r.status_code == 404
