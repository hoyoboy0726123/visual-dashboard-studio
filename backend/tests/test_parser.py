"""parser_service 單元測試（TASK-004）。

以 fake converter 驗證流程（不需安裝 markitdown）：
成功 → 寫入 markdown + 區塊 ready；失敗 → parse_error + 區塊 error。
"""
import types

import pytest

from app.repositories import repo
from app.services.parser_service import ParseError, ParserService


class _FakeConverter:
    def __init__(self, text=None, exc=None):
        self._text = text
        self._exc = exc

    def convert(self, _path):
        if self._exc is not None:
            raise self._exc
        return types.SimpleNamespace(text_content=self._text)


def _make_file(session):
    d = repo.create_dashboard(session, "dash")
    b = repo.create_block(session, d.id, "A")
    f = repo.add_file(session, b.id, filename="a.xlsx", filetype="xlsx", storage_path="/tmp/a.xlsx")
    return b, f


def test_convert_success(session):
    b, f = _make_file(session)
    svc = ParserService(converter=_FakeConverter(text="# 營收\n| 月 | 金額 |"))
    out = svc.convert_and_persist(f.id, session)
    assert out.parse_status == "success"
    assert out.markdown_content.startswith("# 營收")
    assert repo.get_block(session, b.id).status == "ready"


def test_convert_failure(session):
    b, f = _make_file(session)
    svc = ParserService(converter=_FakeConverter(exc=ValueError("壞檔")))
    with pytest.raises(ParseError):
        svc.convert_and_persist(f.id, session)
    files = repo.get_block_files(session, b.id)
    assert files[0].parse_status == "failed"
    assert "壞檔" in files[0].parse_error
    assert repo.get_block(session, b.id).status == "error"
