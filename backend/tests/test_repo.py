"""repo 單元測試（TASK-003）。

重點：區塊隔離查詢、圖表版本化、級聯刪除。
`session` fixture 由 tests/conftest.py 提供（獨立 in-memory SQLite）。
`pip install -r requirements.txt` 後可 `pytest` 直接跑。
"""
from app.repositories import repo


def test_block_isolation(session):
    d = repo.create_dashboard(session, "dash")
    a = repo.create_block(session, d.id, "A")
    b = repo.create_block(session, d.id, "B")
    repo.add_file(session, a.id, filename="a.xlsx", filetype="xlsx", storage_path="/a")
    repo.add_file(session, b.id, filename="b.pdf", filetype="pdf", storage_path="/b")
    repo.add_message(session, a.id, "user", "A message")
    repo.add_message(session, b.id, "user", "B message")

    a_files = repo.get_block_files(session, a.id)
    assert len(a_files) == 1
    assert a_files[0].filename == "a.xlsx"
    assert all(f.block_id == a.id for f in a_files)

    a_msgs = repo.get_messages(session, a.id)
    assert len(a_msgs) == 1
    assert a_msgs[0].content == "A message"


def test_chart_versioning(session):
    d = repo.create_dashboard(session, "dash")
    b = repo.create_block(session, d.id, "A")
    c1 = repo.add_chart(session, b.id, chart_type="bar", option_json="{}")
    assert c1.version == 1 and c1.is_active == 1
    c2 = repo.add_chart(session, b.id, chart_type="line", option_json="{}")
    assert c2.version == 2 and c2.is_active == 1
    active = repo.get_active_chart(session, b.id)
    assert active is not None and active.id == c2.id
    session.refresh(c1)
    assert c1.is_active == 0


def test_cascade_delete(session):
    d = repo.create_dashboard(session, "dash")
    b = repo.create_block(session, d.id, "A")
    repo.add_file(session, b.id, filename="a.xlsx", filetype="xlsx", storage_path="/a")
    repo.add_chart(session, b.id, chart_type="bar", option_json="{}")
    assert repo.delete_block(session, b.id) is True
    assert repo.get_block_files(session, b.id) == []
    assert repo.get_active_chart(session, b.id) is None
