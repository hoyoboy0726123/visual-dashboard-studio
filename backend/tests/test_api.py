"""API 路由測試（TASK-007）：以 FastAPI TestClient 驗證端點。

覆寫 get_session（測試 in-memory DB）與 get_parser（fake converter，免 markitdown）。
`pip install -r requirements.txt` 後可 pytest 直接跑。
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
from app.routers.files import get_parser
from app.services.parser_service import ParserService


class _FakeConv:
    def convert(self, _p):
        return types.SimpleNamespace(text_content="# 範例\n內容")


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
    app.dependency_overrides[get_parser] = lambda: ParserService(converter=_FakeConv())
    # 不使用 context manager，避免觸發 lifespan 對預設 DB 建表
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_dashboard_block_flow(client):
    did = client.post("/api/dashboards", json={"name": "Q3"}).json()["id"]

    r = client.post("/api/blocks", json={"dashboard_id": did, "title": "營收"})
    assert r.status_code == 200
    bid = r.json()["id"]

    assert client.post("/api/blocks", json={"dashboard_id": "nope"}).status_code == 404

    r = client.get(f"/api/blocks/{bid}")
    assert r.status_code == 200
    assert r.json()["files"] == []
    assert r.json()["active_chart"] is None

    assert client.patch(f"/api/blocks/{bid}", json={"title": "新標題"}).json()["title"] == "新標題"

    r = client.get(f"/api/dashboards/{did}")
    assert any(b["id"] == bid for b in r.json()["blocks"])

    assert client.delete(f"/api/blocks/{bid}").status_code == 200
    assert client.get(f"/api/blocks/{bid}").status_code == 404


def test_upload_and_parse(client):
    did = client.post("/api/dashboards", json={"name": "d"}).json()["id"]
    bid = client.post("/api/blocks", json={"dashboard_id": did}).json()["id"]

    r = client.post(f"/api/blocks/{bid}/files", files={"files": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 200
    body = r.json()
    assert body["block_status"] == "ready"
    assert body["files"][0]["parse_status"] == "success"


def test_upload_rejects_bad_type(client):
    did = client.post("/api/dashboards", json={"name": "d"}).json()["id"]
    bid = client.post("/api/blocks", json={"dashboard_id": did}).json()["id"]
    r = client.post(f"/api/blocks/{bid}/files", files={"files": ("m.exe", b"x", "application/octet-stream")})
    assert r.status_code == 400
