"""chart_service 單元測試（TASK-005）：驗證 + 版本化寫入。"""
import json

import pytest

from app.repositories import repo
from app.services import chart_service as cs


def test_validate_accepts_valid():
    opt = {"series": [{"type": "bar", "data": [1, 2, 3]}]}
    assert cs.validate_spec("bar", opt) == opt


def test_validate_rejects_bad_type():
    with pytest.raises(cs.ChartSpecError):
        cs.validate_spec("pie3d", {"series": []})


def test_validate_rejects_non_dict():
    with pytest.raises(cs.ChartSpecError):
        cs.validate_spec("bar", "not-a-dict")


def test_validate_rejects_oversized():
    huge = {"data": ["x" * 1000 for _ in range(500)]}  # > 200KB
    with pytest.raises(cs.ChartSpecError):
        cs.validate_spec("bar", huge)


def test_declaration_shape():
    decl = cs.GENERATE_CHART_DECLARATION
    assert decl["name"] == "generate_chart"
    assert "parameters" in decl  # google-genai function declaration 格式
    assert set(decl["parameters"]["required"]) == {"chart_type", "echarts_option"}


def test_persist_spec_versioning(session):
    d = repo.create_dashboard(session, "dash")
    b = repo.create_block(session, d.id, "A")
    c1 = cs.persist_spec(session, b.id, "bar", {"series": []}, title="營收")
    assert c1.version == 1 and c1.is_active == 1
    c2 = cs.persist_spec(session, b.id, "line", {"series": []})
    assert c2.version == 2
    active = repo.get_active_chart(session, b.id)
    assert active.id == c2.id
    assert json.loads(active.option_json) == {"series": []}
